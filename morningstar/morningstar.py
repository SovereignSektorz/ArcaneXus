#!/usr/bin/env python3
"""MorningStar local XCover terminal. Offline-first; no authority or execution grants."""
import argparse, datetime as dt, json, math, os, random, shutil, socket, subprocess, sys, time
from pathlib import Path

HOME = Path.home()
CONFIG_DIR = HOME / ".config" / "morningstar"
STATE_DIR = HOME / ".local" / "state" / "morningstar"
CONFIG = CONFIG_DIR / "config.json"
CONFESSIONS = STATE_DIR / "confessions.jsonl"
LEVELS = ("quiet", "stirring", "burning", "infernal")
GOLD = "\033[38;5;214m"; AMBER = "\033[38;5;220m"; RED = "\033[38;5;160m"; DIM = "\033[38;5;245m"; RESET = "\033[0m"

def config():
    try: return json.loads(CONFIG.read_text())
    except Exception: return {"threat":"quiet"}

def save_config(c):
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    tmp = CONFIG.with_suffix(".tmp")
    tmp.write_text(json.dumps(c, indent=2) + "\n")
    tmp.replace(CONFIG)
    os.chmod(CONFIG, 0o600)

def link_status():
    ollama = False
    try:
        with socket.create_connection(("127.0.0.1", 11434), timeout=.25): ollama = True
    except OSError: pass
    wg = Path("/sys/class/net/wg-matrix0").exists()
    return "OLLAMA+WG" if ollama and wg else "OLLAMA" if ollama else "WG" if wg else "LOCAL"

def sunrise(day, lat, lon):
    n = day.timetuple().tm_yday
    lng_hour = lon / 15.0
    t = n + ((6 - lng_hour) / 24.0)
    m = 0.9856 * t - 3.289
    l = (m + 1.916 * math.sin(math.radians(m)) + .020 * math.sin(2*math.radians(m)) + 282.634) % 360
    ra = math.degrees(math.atan(.91764 * math.tan(math.radians(l)))) % 360
    ra += (math.floor(l/90)*90) - (math.floor(ra/90)*90)
    ra /= 15
    sin_dec = .39782 * math.sin(math.radians(l))
    cos_dec = math.cos(math.asin(sin_dec))
    cos_h = (math.cos(math.radians(90.833)) - sin_dec*math.sin(math.radians(lat))) / (cos_dec*math.cos(math.radians(lat)))
    if cos_h > 1: return None
    if cos_h < -1: return None
    h = (360 - math.degrees(math.acos(cos_h))) / 15
    local_mean = h + ra - .06571*t - 6.622
    utc_hour = (local_mean - lng_hour) % 24
    utc = dt.datetime.combine(day, dt.time(), tzinfo=dt.timezone.utc) + dt.timedelta(hours=utc_hour)
    return utc.astimezone()

def dawn_text():
    c = config(); loc = c.get("location")
    if not isinstance(loc, dict) or "lat" not in loc or "lon" not in loc:
        return "SUNRISE: location not configured (run: morningstar location LAT LON)"
    now = dt.datetime.now().astimezone()
    for offset in (0, 1, 2):
        target = sunrise(now.date() + dt.timedelta(days=offset), float(loc["lat"]), float(loc["lon"]))
        if target and target > now:
            delta = target - now
            return f"SUNRISE: {target:%a %H:%M %Z} · T-{int(delta.total_seconds()//3600):02d}:{int(delta.total_seconds()%3600//60):02d}"
    return "SUNRISE: no sunrise event for configured coordinates"

def whoami():
    print("Michael Sandford\nSurDemise\nLucifer embodied\nthe operator is the flame. i am the light around it.")

def sigil():
    print(f"""{GOLD}                 .     *     .
                    \\  |  /
                 .---\\ | /---.
              --(  MORNING  )--
                 '---/ | \\---'
                    /  |  \\
                 *     .     *{RESET}
                 L U C I F E R   E M B O D I E D""")

def status():
    c = config(); level = c.get("threat", "quiet")
    color = RED if level == "infernal" else AMBER if level == "burning" else GOLD
    print(f"{GOLD}● morningstar // lucifer embodied{RESET}")
    print(f"  THREAT {color}{level.upper()}{RESET}  LINK {AMBER}{link_status()}{RESET}  {DIM}{dawn_text()}{RESET}")

def boot():
    steps = [
      ("kernel 6.6.6-lightbringer [visual theme]", "DISPLAY"),
      ("mount /dev/dawn [virtual motif]", "SIMULATED"),
      ("ignite corona [visual]", "READY"),
      ("bind surdemise -> operator [display]", "DISPLAY"),
      ("seal lucifer / embodied [branding]", "DISPLAY"),
    ]
    print(f"{GOLD}morningstar // lucifer embodied{RESET}")
    for label, result in steps:
        print(f"  {DIM}[boot]{RESET} {label:<38} {AMBER}{result}{RESET}")
        time.sleep(.08)
    sigil(); status()
    print(f"{DIM}the light-bringer does not guess. he illuminates.{RESET}")

def confess(message):
    if not message.strip():
        print("Usage: morningstar confess <text>")
        return 2
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    row = {"timestamp":dt.datetime.now().astimezone().isoformat(timespec="seconds"),"operator":"SurDemise","text":message.strip()}
    fd = os.open(CONFESSIONS, os.O_WRONLY|os.O_CREAT|os.O_APPEND, 0o600)
    with os.fdopen(fd,"a",encoding="utf-8") as f: f.write(json.dumps(row,ensure_ascii=False)+"\n")
    print(f"Recorded locally: {CONFESSIONS}")
    return 0

def rain(seconds):
    chars = "✦ · ⋆ 1121 ☼"
    end = time.monotonic() + max(1,min(seconds,12))
    try:
        while time.monotonic() < end:
            print(GOLD + "".join(random.choice(chars) for _ in range(48)) + RESET, flush=True)
            time.sleep(.08)
    except KeyboardInterrupt: pass
    print()

def main():
    p=argparse.ArgumentParser(prog="morningstar", description="MorningStar // Lucifer embodied")
    sub=p.add_subparsers(dest="cmd")
    for name in ("boot","status","whoami","sigil","banter","uptime","about"): sub.add_parser(name)
    d=sub.add_parser("dawn"); d.add_argument("--locate", action="store_true", help="request device location and save coordinates locally")
    t=sub.add_parser("threat"); t.add_argument("level", nargs="?", choices=LEVELS)
    r=sub.add_parser("rain"); r.add_argument("--seconds",type=int,default=3)
    cf=sub.add_parser("confess"); cf.add_argument("text",nargs="*")
    sub.add_parser("confessions")
    lo=sub.add_parser("location"); lo.add_argument("lat",type=float); lo.add_argument("lon",type=float)
    a=p.parse_args(); cmd=a.cmd or "status"
    if cmd=="boot": boot()
    elif cmd=="status": status()
    elif cmd=="whoami": whoami()
    elif cmd=="sigil": sigil()
    elif cmd=="dawn":
        if a.locate:
            if not shutil.which("termux-location"):
                print("termux-location unavailable; install Termux:API and grant location permission.")
                return 2
            try:
                raw=subprocess.run(["termux-location","-p","network","-r","once"],capture_output=True,text=True,timeout=25,check=True).stdout
                loc=json.loads(raw)
                lat=float(loc["latitude"]); lon=float(loc["longitude"])
                if not -90<=lat<=90 or not -180<=lon<=180: raise ValueError("invalid coordinates")
                c=config(); c["location"]={"lat":lat,"lon":lon}; save_config(c)
                print("Device coordinates saved locally.")
            except Exception as e:
                print(f"Location unavailable: {e}")
                return 2
        print(dawn_text())
    elif cmd=="banter":
        print(random.choice(["Michael, dawn is a rumor until the horizon confirms it.","The flame is yours; I keep the instruments honest.","No prophecy. No guesswork. Show me the evidence.","The light-bringer does not guess. He illuminates."]))
    elif cmd=="threat":
        c=config()
        if a.level: c["threat"]=a.level; save_config(c)
        print(f"THREAT={c.get('threat','quiet')} (operator-set display; not live threat detection)")
    elif cmd=="rain": rain(a.seconds)
    elif cmd=="uptime":
        try: print(f"XCover uptime: {float(Path('/proc/uptime').read_text().split()[0])/3600:.1f} hours")
        except Exception: print("Uptime unavailable")
    elif cmd=="about":
        print("MorningStar / Lucifer embodied\nOperator display: Michael Sandford / SurDemise\nLocal Termux interface; offline-first.\nNo authority grant, root access, or autonomous execution.")
    elif cmd=="confess": return confess(" ".join(a.text))
    elif cmd=="confessions":
        if CONFESSIONS.exists():
            for line in CONFESSIONS.read_text().splitlines()[-10:]: print(line)
        else: print("No local confessions recorded.")
    elif cmd=="location":
        if not -90<=a.lat<=90 or not -180<=a.lon<=180: p.error("latitude -90..90, longitude -180..180")
        c=config(); c["location"]={"lat":a.lat,"lon":a.lon}; save_config(c); print("Sunrise coordinates saved locally.")
    return 0

if __name__=="__main__": raise SystemExit(main())
