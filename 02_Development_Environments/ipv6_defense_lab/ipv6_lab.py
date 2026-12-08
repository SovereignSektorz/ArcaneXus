#!/usr/bin/env python3
"""ArcaneXus IPv6 defensive lab: offline parser, local posture audit, SQLite evidence."""
import argparse, datetime as dt, ipaddress, json, platform, shutil, sqlite3, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DB = ROOT / "findings.sqlite3"
REPORT = ROOT / "latest_audit.json"
EXT = {0: "Hop-by-Hop", 43: "Routing", 44: "Fragment", 51: "AH", 60: "Destination Options", 135: "Mobility"}

def parse_ipv6(raw):
    if len(raw) < 40: raise ValueError("truncated IPv6 base header")
    if raw[0] >> 4 != 6: raise ValueError("not IPv6")
    plen = int.from_bytes(raw[4:6], "big")
    if plen and len(raw) < 40 + plen: raise ValueError("truncated IPv6 payload")
    end = min(len(raw), 40 + plen) if plen else len(raw)
    nxt, off, chain, frag = raw[6], 40, [], None
    for _ in range(32):
        if nxt not in EXT: break
        typ, here = nxt, off
        if typ == 44:
            if off + 8 > end: raise ValueError("truncated Fragment header")
            nxt = raw[off]
            field = int.from_bytes(raw[off+2:off+4], "big")
            frag = {"offset_units": (field >> 3) & 0x1fff, "more": bool(field & 1), "identification": int.from_bytes(raw[off+4:off+8], "big")}
            size = 8
        elif typ == 51:
            if off + 2 > end: raise ValueError("truncated AH header")
            nxt, size = raw[off], (raw[off+1] + 2) * 4
        else:
            if off + 2 > end: raise ValueError("truncated extension header")
            nxt, size = raw[off], (raw[off+1] + 1) * 8
        if off + size > end: raise ValueError(f"truncated {EXT[typ]} header")
        chain.append({"type": typ, "name": EXT[typ], "offset": here, "length": size})
        off += size
    else: raise ValueError("extension-header chain exceeds 32 headers")
    return {"source": str(ipaddress.IPv6Address(raw[8:24])), "destination": str(ipaddress.IPv6Address(raw[24:40])),
            "payload_length": plen, "extension_headers": chain, "final_next_header": nxt,
            "transport_offset": off, "fragment": frag, "captured_length": len(raw)}

def read_sysctl(key):
    try: return (Path("/proc/sys") / key.replace(".", "/")).read_text().strip()
    except OSError: return None

def listeners():
    out = []
    for name in ("tcp", "tcp6", "udp", "udp6"):
        try: lines = (Path("/proc/net") / name).read_text().splitlines()[1:]
        except OSError: continue
        for line in lines:
            c = line.split()
            if len(c) < 4 or (name.startswith("tcp") and c[3] != "0A"): continue
            try: port = int(c[1].split(":")[1], 16)
            except (ValueError, IndexError): continue
            out.append({"protocol": name, "local_address_hex": c[1].split(":")[0], "port": port, "state": c[3]})
    return out

def package_versions():
    if not shutil.which("dpkg-query"): return {}
    result = {}
    for name in ("linux-image-amd64", "linux-image-cloud-amd64", "linux-libc-dev", "iptables", "nftables"):
        p = subprocess.run(["dpkg-query", "-W", "-f=${Version}", name], capture_output=True, text=True)
        if p.returncode == 0: result[name] = p.stdout.strip()
    return result

def audit():
    now = dt.datetime.now(dt.timezone.utc).isoformat()
    data = {"timestamp_utc": now, "device": platform.node(), "system": platform.platform(),
      "kernel": __import__("os").uname().release, "machine": platform.machine(), "python": platform.python_version(),
      "ipv6_disable": read_sysctl("net.ipv6.conf.all.disable_ipv6"),
      "ipv6_forwarding": read_sysctl("net.ipv6.conf.all.forwarding"),
      "accept_ra": read_sysctl("net.ipv6.conf.default.accept_ra"),
      "conntrack_max": read_sysctl("net.netfilter.nf_conntrack_max"),
      "packages": package_versions(), "local_listeners": listeners(),
      "scope": "local-device-only; no packets transmitted"}
    with sqlite3.connect(DB) as con:
        con.execute("CREATE TABLE IF NOT EXISTS audits(id INTEGER PRIMARY KEY,timestamp_utc TEXT,kernel TEXT,system_json TEXT,posture_json TEXT,listeners_json TEXT)")
        con.execute("INSERT INTO audits(timestamp_utc,kernel,system_json,posture_json,listeners_json) VALUES(?,?,?,?,?)",
          (now,data["kernel"],json.dumps({k:data[k] for k in ("device","system","machine","python")}),
           json.dumps({k:data[k] for k in ("ipv6_disable","ipv6_forwarding","accept_ra","conntrack_max","packages")}),
           json.dumps(data["local_listeners"])))
    REPORT.write_text(json.dumps(data,indent=2)+"\n")
    print(json.dumps(data,indent=2))
    print(f"\nEvidence: {DB}\nReport:   {REPORT}")

def self_test():
    src,dst=ipaddress.IPv6Address("2001:db8::1").packed,ipaddress.IPv6Address("2001:db8::2").packed
    ext=bytes([17,0,1,0,0,0,0,0]); udp=bytes.fromhex("1234567800080000")
    h=bytes([0x60,0,0,0])+len(ext+udp).to_bytes(2,"big")+bytes([60,64])+src+dst
    p=parse_ipv6(h+ext+udp)
    assert p["transport_offset"]==48 and p["final_next_header"]==17 and p["extension_headers"][0]["name"]=="Destination Options"
    fh=bytes([17,0,0,1,0,0,0,9])
    h2=bytes([0x60,0,0,0])+len(fh+udp).to_bytes(2,"big")+bytes([44,64])+src+dst
    p2=parse_ipv6(h2+fh+udp)
    assert p2["fragment"]["more"] and p2["fragment"]["identification"]==9
    try: parse_ipv6(h[:20])
    except ValueError: pass
    else: raise AssertionError("truncation test failed")
    print("SELF-TEST PASS: base header, Destination Options, Fragment header, truncation")

def main():
    ap=argparse.ArgumentParser(description=__doc__); sp=ap.add_subparsers(dest="cmd",required=True)
    sp.add_parser("audit",help="audit this device only; no network probes")
    sp.add_parser("self-test",help="run offline parser tests")
    ph=sp.add_parser("parse-hex",help="parse supplied IPv6 packet hex offline"); ph.add_argument("hex")
    a=ap.parse_args()
    if a.cmd=="audit": audit()
    elif a.cmd=="self-test": self_test()
    else: print(json.dumps(parse_ipv6(bytes.fromhex(a.hex.replace(":","").replace(" ",""))),indent=2))

if __name__=="__main__": main()
