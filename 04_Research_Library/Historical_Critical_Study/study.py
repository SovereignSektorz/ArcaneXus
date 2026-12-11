#!/usr/bin/env python3
"""Offline historical-critical study corpus: browse, search, and export."""
import argparse, json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
DATA=ROOT/"data"/"corpus.json"

def load():
    d=json.loads(DATA.read_text(encoding="utf-8"))
    assert d["schema_version"]==1
    ids=[x["id"] for x in d["case_studies"]]
    assert len(ids)==len(set(ids))
    assert all(x.get("caution") for x in d["case_studies"])
    return d

def search(d, term):
    q=term.casefold()
    rows=[]
    for x in d["case_studies"]:
        hay=" ".join([x["id"],x["title"],x["historical_question"],*x["anchors"],x["caution"]]).casefold()
        if q in hay: rows.append(x)
    for x in d["periods"]:
        if q in (x["period"]+" "+" ".join(x["topics"])).casefold():
            rows.append({"id":x["id"],"title":x["period"],"topics":x["topics"]})
    return rows

def markdown(d):
    out=["# "+d["title"],"",d["scope"],"","## Method"]
    out += ["- **"+x["name"]+"** — "+x["purpose"] for x in d["method"]["methods"]]
    out += ["","### Epistemic limits"]+["- "+x for x in d["method"]["limits"]]
    out += ["","## Historical periods"]
    for p in d["periods"]:
        out += ["","### "+p["period"]+" ("+p["date_range"]+")"]+["- "+t for t in p["topics"]]
    out += ["","## Case studies"]
    for c in d["case_studies"]:
        out += ["","### "+c["title"],c["historical_question"],"**Evidence anchors:** "+", ".join(c["anchors"]),"**Critical caution:** "+c["caution"]]
    out += ["","## Chronology"]
    out += ["- **"+x["date"]+"** — "+x["event"]+" ["+x["confidence"]+"]" for x in d["chronology"]]
    out += ["","## Further reading"]
    out += ["- "+x["author"]+", *"+x["title"]+"* ("+x["type"]+")." for x in d["bibliography_starters"]]
    out += ["","## Use note","This is an offline research index, not a fully sourced critical edition. Verify quotations, translations, dates, and contested reconstructions against specialist editions and current scholarship."]
    return "\n".join(out)+"\n"

def main():
    p=argparse.ArgumentParser()
    p.add_argument("command",choices=["validate","search","export"])
    p.add_argument("term",nargs="?")
    a=p.parse_args(); d=load()
    if a.command=="validate":
        print(json.dumps({"ok":True,"methods":len(d["method"]["methods"]),"periods":len(d["periods"]),"case_studies":len(d["case_studies"]),"chronology":len(d["chronology"])}))
    elif a.command=="search":
        if not a.term: p.error("search requires a term")
        print(json.dumps(search(d,a.term),indent=2,ensure_ascii=False))
    else:
        out=ROOT/"docs"/"historical_critical_study.md"
        out.parent.mkdir(exist_ok=True)
        out.write_text(markdown(d),encoding="utf-8")
        print(out)
if __name__=="__main__": main()
