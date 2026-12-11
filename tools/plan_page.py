#!/usr/bin/env python3
"""
plan_page.py - the posting calendar as a claude.ai page (Artifact with a shared database).

The calendar is edited on that page: every change is saved at once in the page's database,
with no key or setup. calendar.json in this repo is its copy for the finder and the tools.

  python3 tools/plan_page.py page            build/plan/: index.html + t/<id>.jpg (catalog of all posts)
  python3 tools/plan_page.py docs            build/plan-docs/<doc>.json from calendar.json (to seed the page)
  python3 tools/plan_page.py pull <dir>      calendar.json from documents read with ArtifactData (out_dir)

Page: https://claude.ai/artifact/... (see .claude/instagram/plan.md). Database collection "plan",
one document per post: {folder, at: day|posted|queue|spare, date, time, order, note, url, ready,
kind, work, video, same_file, t}. Rebuild the finder first (tools/build_index.py) so new posts
are in the catalog, then republish the page with the Artifact tool (same url).
"""

import datetime as dt
import glob
import json
import os
import re
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
CAL = os.path.join(REPO, ".claude", "instagram", "calendar.json")
AN = os.path.join(REPO, ".claude", "instagram", "analytics.json")
OUT = os.path.join(REPO, "build", "plan")
DOCS = os.path.join(REPO, "build", "plan-docs")
FINDER = "https://xrweb.studio/insta.art/"
DAYN = ["Pzt", "Sal", "Çrş", "Per", "Cum", "Cmt", "Paz"]
DATED = ("date", "day", "time", "week")


def doc_id(folder):
    return folder.replace("/", "~")


def catalog():
    page = open(os.path.join(REPO, "index.html"), encoding="utf-8").read()
    data = json.loads(re.search(r"^const DATA = (\[.*\]);$", page, re.M).group(1))
    an = {p["folder"]: p["date"] for p in json.load(open(AN, encoding="utf-8"))["posts"] if p.get("folder")}
    items = []
    os.makedirs(os.path.join(OUT, "t"), exist_ok=True)
    for d in data:
        if d["group"] in ("recordings", "playbook"):
            continue
        m = re.search(r"\b(19|20)\d{2}\b", (d.get("caption") or "").split("\n")[1] if "\n" in (d.get("caption") or "") else "")
        it = {"id": d["id"], "f": d["path"], "t": d["title"], "k": d["kind"], "g": d["group"],
              "y": int(m.group(0)) if m else 0, "w": d.get("work") or "", "n": len(d.get("slides") or []),
              "v": bool(d.get("videos")), "ap": an.get(d["path"], ""), "th": ""}
        src = os.path.join(REPO, d["thumb"]) if d.get("thumb") else ""
        if src and os.path.exists(src):
            dst = os.path.join(OUT, "t", d["id"] + ".jpg")
            if not os.path.exists(dst) or os.path.getmtime(dst) < os.path.getmtime(src):
                with Image.open(src) as im:
                    im = im.convert("RGB")
                    im.thumbnail((240, 420), Image.LANCZOS)
                    im.save(dst, quality=80)
            it["th"] = "t/" + d["id"] + ".jpg"
        items.append(it)
    return items


def page():
    cal = json.load(open(CAL, encoding="utf-8"))
    cat = {"slots": cal.get("days", ["Pzt", "Çrş", "Cum", "Cmt"]), "finder": FINDER, "items": catalog()}
    tpl = open(os.path.join(HERE, "plan_page.html"), encoding="utf-8").read()
    js = json.dumps(cat, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    open(os.path.join(OUT, "index.html"), "w", encoding="utf-8").write(tpl.replace("/*__CATALOG__*/", js))
    print(f"{OUT}/index.html · {len(cat['items'])} posts · {len(glob.glob(OUT + '/t/*.jpg'))} thumbnails")


def to_docs(cal):
    docs = {}
    for p in cal.get("posts", []):
        e = {k: v for k, v in p.items() if k not in ("day", "week", "status")}
        e["at"] = "posted" if p.get("status") == "posted" else "day"
        if p.get("status") == "ready":
            e["ready"] = True
        docs[doc_id(p["folder"])] = e
    for i, q in enumerate(cal.get("queue", [])):
        e = {k: v for k, v in q.items() if k not in DATED + ("status",)}
        e.update(at="queue", order=(i + 1) * 1000)
        if q.get("status") == "ready":
            e["ready"] = True
        docs[doc_id(q["folder"])] = e
    notes = cal.get("spare_notes", {})
    for i, f in enumerate(cal.get("spare", [])):
        e = {"folder": f, "at": "spare", "order": (i + 1) * 1000}
        if notes.get(f):
            e["note"] = notes[f]
        docs[doc_id(f)] = e
    return {k: {kk: vv for kk, vv in v.items() if vv not in ("", None)} for k, v in docs.items()}


ORDER = ["date", "day", "time", "week", "kind", "folder", "work", "note", "video", "status", "url", "same_file"]


def ordered(e):
    """calendar.json's usual field order, so a sync does not reshuffle every entry."""
    return {k: e[k] for k in sorted(e, key=lambda k: ORDER.index(k) if k in ORDER else len(ORDER))}


def from_docs(docs, cal):
    w1 = dt.date.fromisoformat(cal["week1_monday"])
    posts, queue, spare, notes = [], [], [], {}
    for e in docs:
        e = {k: v for k, v in e.items() if k not in ("t", "at", "order", "ready")} | {"_at": e.get("at"), "_o": e.get("order", 0), "_r": e.get("ready")}
        at = e.pop("_at"); order = e.pop("_o"); ready = e.pop("_r")
        if at in ("day", "posted"):
            d = dt.date.fromisoformat(e["date"])
            p = {"date": e.pop("date"), "day": DAYN[d.weekday()], "time": e.pop("time", "19:00" if at == "day" else ""),
                 "week": (d - w1).days // 7 + 1, **e}
            if at == "posted":
                p["status"] = "posted"
            elif ready:
                p["status"] = "ready"
            posts.append(p)
        elif at == "queue":
            e.pop("date", None); e.pop("time", None)
            if ready:
                e["status"] = "ready"
            queue.append((order, e))
        elif at == "spare":
            spare.append((order, e["folder"]))
            if e.get("note"):
                notes[e["folder"]] = e["note"]
    cal["posts"] = [ordered(p) for p in sorted(posts, key=lambda p: p["date"])]
    cal["queue"] = [ordered(e) for _, e in sorted(queue, key=lambda x: x[0])]
    cal["spare"] = [f for _, f in sorted(spare)]
    cal["spare_notes"] = notes
    return cal


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "page"
    if cmd == "page":
        page()
    elif cmd == "docs":
        docs = to_docs(json.load(open(CAL, encoding="utf-8")))
        os.makedirs(DOCS, exist_ok=True)
        for f in glob.glob(DOCS + "/*.json"):
            os.remove(f)
        for k, v in docs.items():
            json.dump(v, open(os.path.join(DOCS, k + ".json"), "w", encoding="utf-8"), ensure_ascii=False)
        print(f"{len(docs)} documents in {DOCS}")
    elif cmd == "pull":
        files = glob.glob(os.path.join(sys.argv[2], "**", "*.json"), recursive=True)
        docs = []
        for f in files:
            j = json.load(open(f, encoding="utf-8"))
            docs.append(j.get("data", j) if isinstance(j, dict) and "folder" not in j else j)
        cal = from_docs(docs, json.load(open(CAL, encoding="utf-8")))
        open(CAL, "w", encoding="utf-8").write(json.dumps(cal, ensure_ascii=False, indent=1) + "\n")
        print(f"calendar.json: {len(cal['posts'])} dated, {len(cal['queue'])} queued, {len(cal['spare'])} spares")


if __name__ == "__main__":
    main()
