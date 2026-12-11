#!/usr/bin/env python3
"""
build_index.py - write index.html at the repo root: a small finder for every
post folder under posts/ (reels, carousels, single posts), with full-quality
files, download and share buttons, and the caption / alt text / notes inline
with copy buttons.

Usage
  python3 tools/build_index.py

Run it again whenever posts change. The page uses relative links, so it works
on GitHub Pages (or any static host) straight from the repo.
"""

import html
import json
import os
import re
import subprocess
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
POSTS = os.path.join(REPO, "posts")

GROUPS = [
    ("takvim", "Takvim"),
    ("feed", "Feed"),
    ("kopstal", "Kopstal reels"),
    ("milan", "Milano reels"),
    ("editoryel", "Editöryel"),
    ("single", "Tekli post"),
    ("details", "Detay carousel"),
    ("process-carousel", "Süreç carousel"),
    ("editorial", "Editoryel carousel'ler"),
    ("portfolio", "Portfolyo"),
    ("montage", "Müzikli montaj"),
    ("recordings", "Süreç kayıtları"),
    ("dated", "İlk hafta"),
    ("analytics", "Analytics"),
    ("analiz", "Analytics analiz"),
    ("playbook", "Playbook"),
    ("playbook-v2", "Playbook V2"),
]
NESTED = ("kopstal", "milan", "editorial", "single", "details", "process-carousel", "portfolio", "recordings", "montage",
          "playbook")

# Videos are served from the insta-art-archive repo (same paths under posts/),
# so this site stays under the 1 GB Pages limit. Full quality, nothing re-encoded.
# Empty string: videos are loaded from this site (local use).
MEDIA_BASE = os.environ.get("MEDIA_BASE", "https://raw.githubusercontent.com/decentralize-dfw/insta-art-archive/main/")
# Files stored with Git LFS in the archive are served from here instead.
LFS_BASE = "https://media.githubusercontent.com/media/decentralize-dfw/insta-art-archive/main/"


def read(path):
    try:
        return open(path, encoding="utf-8").read().strip()
    except OSError:
        return ""


def item(folder, rel, group):
    files = sorted(os.listdir(folder))
    spec = {}
    if "spec.json" in files:
        spec = json.load(open(os.path.join(folder, "spec.json"), encoding="utf-8"))
    if spec.get("hidden"):
        return None
    caption = read(os.path.join(folder, "caption.txt"))
    title = caption.splitlines()[0] if caption else os.path.basename(folder)
    slides = [f for f in files if re.fullmatch(r"\d+\.(?:jpg|png)", f)]
    videos = list(dict.fromkeys([*spec.get("videos", []), *(f for f in files if f.endswith(".mp4"))]))
    if spec.get("type") == "carousel" and videos and slides:
        kind = "carousel"
    elif videos:
        kind = "süreç" if spec.get("camera") == "static" else "reel"
    elif slides:
        kind = "carousel" if len(slides) > 1 else "post"
    else:
        return None
    return {
        "id": rel.replace("/", "-"),
        "group": group,
        **({"collections": spec["collections"]} if spec.get("collections") else {}),
        **({"assetAlt": spec["assetAlt"]} if spec.get("assetAlt") else {}),
        **({"attachments": spec["attachments"]} if spec.get("attachments") else {}),
        "path": rel,
        "title": title,
        "kind": kind,
        "videos": videos,
        **({"lfs": True} if spec.get("lfs") else {}),
        "cover": next((name for name in ("cover.png", "cover.jpg") if name in files), slides[0] if slides else ""),
        # a video can have its own cover: cover-<video name>.jpg (e.g. test versions)
        "covers": {v: next(f"cover-{v[:-4]}.{ext}" for ext in ("png", "jpg") if f"cover-{v[:-4]}.{ext}" in files)
                   for v in videos if any(f"cover-{v[:-4]}.{ext}" in files for ext in ("png", "jpg"))},
        "slides": slides,
        "work": spec.get("work", ""),
        "caption": caption,
        "alt": read(os.path.join(folder, "alt.txt")),
        "notes": read(os.path.join(folder, "notes.md")),
    }


CALENDAR = os.path.join(REPO, ".claude", "instagram", "calendar.json")
ANALYTICS = os.path.join(REPO, ".claude", "instagram", "analytics.json")
ANALIZ = os.path.join(REPO, ".claude", "instagram", "analiz.md")
PLAYBOOK = os.path.join(REPO, ".claude", "instagram", "playbook.md")
PLAYBOOK_V2 = os.path.join(REPO, ".claude", "instagram", "playbook-v2.html")


def analytics():
    try:
        return json.load(open(ANALYTICS, encoding="utf-8"))
    except (OSError, ValueError):
        return {"posts": []}


def cal_json():
    try:
        return json.load(open(CALENDAR, encoding="utf-8"))
    except (OSError, ValueError):
        return {"posts": [], "queue": [], "spare": []}


def tasks():
    try:
        return json.load(open(CALENDAR, encoding="utf-8")).get("tasks", [])
    except (OSError, ValueError):
        return []


def inline(t):
    t = html.escape(t, quote=False)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    return re.sub(r"`(.+?)`", r"<code>\1</code>", t)


def md(text):
    """The small Markdown used in analiz.md: headings, paragraphs, lists, tables, bold, code."""
    out, para, lst, tbl = [], [], None, []

    def flush():
        nonlocal para, lst, tbl
        if para:
            out.append("<p>" + inline(" ".join(para)) + "</p>")
        if lst:
            tag, items = lst
            out.append(f"<{tag}>" + "".join(items) + f"</{tag}>")
        if tbl:
            rows = [[c.strip() for c in r.strip().strip("|").split("|")] for r in tbl
                    if not re.fullmatch(r"\|?[\s:|-]+\|?", r.strip())]
            head, body = rows[0], rows[1:]
            out.append('<div class="tw"><table><thead><tr>' + "".join(f"<th>{inline(c)}</th>" for c in head)
                       + "</tr></thead><tbody>" + "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>"
                                                         for r in body) + "</tbody></table></div>")
        para, lst, tbl = [], None, []

    for line in text.splitlines():
        st = line.strip()
        if not st:
            flush()
            continue
        if st.startswith("|"):
            if para or lst:
                flush()
            tbl.append(st)
            continue
        if tbl:
            flush()
        m = re.match(r"(#{1,3}) (.*)", st)
        if m:
            flush()
            n = len(m.group(1))
            out.append(f"<h{n + 1}>{inline(m.group(2))}</h{n + 1}>")
            continue
        m = re.match(r"(-|\d+\.) (.*)", st)
        if m and not line.startswith("    "):
            tag = "ol" if m.group(1)[0].isdigit() else "ul"
            if para:
                flush()
            if lst and lst[0] != tag:
                flush()
            lst = lst or (tag, [])
            lst[1].append("<li>" + inline(m.group(2)) + "</li>")
            continue
        if lst and line.startswith("  "):
            lst[1][-1] = lst[1][-1][:-5] + "<br>" + inline(st) + "</li>"
            continue
        para.append(st)
    flush()
    return "\n".join(out)


PB_SECTIONS = ("Reel formatları", "Carousel ve gönderi formatları", "Melez formatlar", "Duranlar",
               "2019–2020 arşivi", "Yeni öneriler")


def playbook():
    """playbook.md -> intro html, sections of format cards (with their example posts), outro html."""
    text = read(PLAYBOOK)
    if not text:
        return {"intro": "", "sections": [], "outro": ""}
    parts = re.split(r"(?m)^## ", text)
    intro, sections, outro = [parts[0]], [], []
    for part in parts[1:]:
        title, _, body = part.partition("\n")
        if title.strip() in PB_SECTIONS:
            blocks = re.split(r"(?m)^### ", body)
            cards = []
            for b in blocks[1:]:
                head, _, rest = b.partition("\n")
                bits = [x.strip() for x in head.split("·")]
                code, name = bits[0], bits[1] if len(bits) > 1 else ""
                status = next((x for x in bits[2:] if x in ("kesin", "koşullu", "test", "durdu", "öneri")), "")
                role = next((x[4:].strip() for x in bits[2:] if x.startswith("rol:")), "")
                fields, examples = [], []
                for line in rest.splitlines():
                    sub = re.match(r"\s+(?:-|\d+\.) (.*)", line)
                    if sub and fields:                      # an indented item belongs to the field above
                        tag = "ol" if line.strip()[0].isdigit() else "ul"
                        item = f"<li>{inline(sub.group(1))}</li>"
                        v = fields[-1][1]
                        fields[-1][1] = (v[: -len(f"</{tag}>")] + item + f"</{tag}>" if v.endswith(f"</{tag}>")
                                         else v + f"<{tag}>{item}</{tag}>")
                        continue
                    m = re.match(r"- \*\*(.+?):\*\*\s*(.*)", line.strip())
                    if not m:
                        continue
                    if m.group(1) == "Örnek":
                        for ex in m.group(2).split(" + "):
                            pm = re.search(r"`([^`]+)`", ex)
                            note = re.search(r"\((.*)\)\s*$", ex)
                            if pm:
                                examples.append({"path": pm.group(1), "note": note.group(1) if note else ""})
                    else:
                        fields.append([m.group(1), inline(m.group(2))])
                for ex in examples:                         # a named video in the note: open that one
                    vm = re.search(r"([\w-]+\.mp4)", ex["note"])
                    ex["video"] = vm.group(1) if vm else ""
                cards.append({"code": code, "name": name, "status": status, "role": role,
                              "fields": fields, "examples": examples})
            sections.append({"title": title.strip(), "intro": md(blocks[0]), "cards": cards})
        elif sections:
            outro.append("## " + part)
        else:
            intro.append("## " + part)
    return {"intro": md("".join(intro)), "sections": sections, "outro": md("".join(outro))}


def calendar():
    """folder path -> calendar entry (date, day, time, note)."""
    try:
        posts = json.load(open(CALENDAR, encoding="utf-8"))["posts"]
    except (OSError, KeyError, ValueError):
        return {}
    return {p["folder"]: p for p in posts}


THUMBS = os.path.join(REPO, "thumbs")


def thumb(it):
    """Small preview for the grid and calendar cards (the full file opens on tap)."""
    if not it["cover"]:
        return ""
    from PIL import Image
    src = os.path.join(REPO, it["path"], it["cover"])
    name = it["id"] + ".jpg"
    dst = os.path.join(THUMBS, name)
    if not os.path.exists(dst) or os.path.getmtime(dst) < os.path.getmtime(src):
        os.makedirs(THUMBS, exist_ok=True)
        with Image.open(src) as im:
            im = im.convert("RGB")
            im.thumbnail((360, 640), Image.LANCZOS)
            im.save(dst, quality=82)
    return "thumbs/" + name


def recordings(folder, rel):
    """posts/recordings/<work>/videos.json: every video in the archive is its own post."""
    m = json.load(open(os.path.join(folder, "videos.json"), encoding="utf-8"))
    caption = read(os.path.join(folder, "caption.txt"))
    work = caption.splitlines()[0] if caption else m["work"]
    out = []
    for v in m["videos"]:
        out.append({
            "id": f"rec-{m['work']}-{v['id']}",
            "group": "recordings",
            "path": rel,
            "vpath": v["vpath"],
            "lfs": v.get("lfs", False),
            "title": f"{v['name']} · {v['duration']}",
            "kind": work,
            "videos": [v["file"]],
            "cover": v["cover"],
            "slides": [],
            "caption": caption,
            "alt": v["alt"],
            "notes": f"{v['name']} · {v['duration']}\narşiv: {v['vpath']}/{v['file']}",
        })
    return out


def apply_publication(it, cal, posted):
    c = cal.get(it["path"])
    it["date"] = c["date"] if c else ""
    it["when"] = f'{c["date"]} {c["day"]} {c.get("time", "")}'.strip() if c else ""
    it["note"] = c.get("note", "") if c else ""
    it["week"] = c.get("week", 0) if c else 0
    it["ckind"] = c.get("kind", "") if c else ""
    it["cvideo"] = c.get("video", "") if c else ""
    it["publishStatus"] = c.get("status", "") if c else ""
    p = posted.get(it["path"]) if it["group"] != "recordings" else None
    if c and c.get("status") == "posted" and it["group"] != "recordings":
        # posted in the calendar: checked everywhere the post shows, Analytics entry or not
        a = p or {}
        p = {"date": c["date"], "url": c.get("url") or a.get("url") or "", "video": c.get("video") or a.get("video") or "",
             "same_file": c.get("same_file", a.get("same_file"))}
    it["posted"] = {"date": p["date"], "url": p.get("url") or "", "video": p.get("video") or "",
                    "other": p.get("same_file") is False} if p else None


def upload_times():
    """First addition of each post folder to the repo, in Unix seconds."""
    # Keep the timestamps already exported to the dashboard when generating from a shallow clone.
    page = read(os.path.join(REPO, "index.html"))
    match = re.search(r"^const DATA = (\[.*\]);$", page, re.MULTILINE)
    known = {}
    if match:
        known = {item["path"]: item["uploadedAt"] for item in json.loads(match.group(1))
                 if "uploadedAt" in item}

    try:
        history = subprocess.run(
            ["git", "-c", "core.quotePath=false", "log", "--first-parent", "--reverse",
             "--no-renames", "--diff-filter=A", "--name-only", "--format=@%ct", "--", "posts"],
            cwd=REPO, check=True, capture_output=True, encoding="utf-8",
        ).stdout
    except (OSError, subprocess.CalledProcessError):
        return known

    for line in history.splitlines():
        if line.startswith("@"):
            timestamp = int(line[1:])
        elif line.startswith("posts/"):
            known.setdefault(line.rsplit("/", 1)[0], timestamp)
    return known


def collect():
    cal = calendar()
    posted = {p["folder"]: p for p in analytics()["posts"] if p.get("folder")}
    out = []
    for name in sorted(os.listdir(POSTS)):
        top = os.path.join(POSTS, name)
        if not os.path.isdir(top):
            continue
        if name in NESTED:
            for sub in sorted(os.listdir(top)):
                p = os.path.join(top, sub)
                if os.path.isdir(p) and os.path.exists(os.path.join(p, "videos.json")):
                    out += recordings(p, f"posts/{name}/{sub}")
                elif os.path.isdir(p):
                    it = item(p, f"posts/{name}/{sub}", name)
                    if it:
                        out.append(it)
        else:
            it = item(top, f"posts/{name}", "dated")
            if it:
                out.append(it)
    uploaded = upload_times()
    build_time = int(time.time())
    for it in out:
        apply_publication(it, cal, posted)
        it["thumb"] = thumb(it)
        it["uploadedAt"] = uploaded.get(it["path"], build_time)
    return out


PAGE = r"""<!doctype html>
<html lang="tr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>yigitozen.art · posts</title>
<style>
:root { --fg:#000; --bg:#fff; --muted:#777; --line:#e5e5e5; --soft:#f5f5f5; }
* { box-sizing:border-box; }
body { margin:0; background:var(--bg); color:var(--fg);
  font:15px/1.45 -apple-system, BlinkMacSystemFont, "Helvetica Neue", Arial, sans-serif; }
header { position:sticky; top:0; z-index:5; background:var(--bg); border-bottom:1px solid var(--line);
  padding:12px 16px; }
h1 { font-size:15px; font-weight:600; margin:0 0 10px; letter-spacing:.02em; }
.bar { display:flex; gap:8px; flex-wrap:wrap; align-items:center; }
.tab { border:1px solid var(--fg); background:var(--bg); color:var(--fg); padding:6px 10px;
  font:inherit; font-size:13px; cursor:pointer; }
.tab.on { background:var(--fg); color:var(--bg); }
input[type=search] { flex:1 1 160px; min-width:0; border:1px solid var(--line); padding:7px 10px; font:inherit; }
main { padding:16px; max-width:1200px; margin:0 auto; }
.grid { display:grid; grid-template-columns:repeat(auto-fill, minmax(160px, 1fr)); gap:14px; }
.card { cursor:pointer; position:relative; }
.ok { position:absolute; top:5px; left:5px; z-index:2; width:22px; height:22px; display:block; }
.ok svg { display:block; filter:drop-shadow(0 0 1px #fff) drop-shadow(0 0 1px #fff); }
.ok:hover::after { content:attr(data-tip); position:absolute; left:26px; top:1px; white-space:nowrap;
  background:#000; color:#fff; font-size:11px; padding:2px 6px; }
.cell.task { background:#fff; color:#000; border-color:var(--line); cursor:pointer; }
.cell .tk { margin-top:2px; padding-top:2px; border-top:1px dashed #bbb; font-size:9px; color:#333; word-break:break-word; }
.tasks { margin:16px 0 0; font-size:13px; }
.tasks h3, .an h3 { font-size:13px; text-transform:uppercase; letter-spacing:.06em; margin:22px 0 8px; }
.tasks li { margin:3px 0; }
.an { font-size:13px; }
.an .meta { color:var(--muted); font-size:12px; }
.tw { overflow-x:auto; margin:6px 0 10px; }
.tw table { border-collapse:collapse; font-size:12px; min-width:100%; }
.tw th, .tw td { border-bottom:1px solid var(--line); padding:4px 6px; text-align:right; white-space:nowrap; vertical-align:middle; }
.tw th { font-weight:600; font-size:11px; color:var(--muted); }
.tw th:first-child, .tw td:first-child, .tw .l { text-align:left; }
.an tr[data-id] { cursor:pointer; }
.an td img { width:28px; height:35px; object-fit:cover; vertical-align:middle; margin-right:6px; background:var(--soft); }
.rets { display:grid; grid-template-columns:repeat(auto-fill, minmax(150px, 1fr)); gap:10px; }
.rets img { width:100%; display:block; border:1px solid var(--line); }
.rets div { font-size:11px; margin-top:3px; }
.an details { border-top:1px solid var(--line); padding:10px 0; }
.an summary { cursor:pointer; font-weight:600; }
.an-dist { display:flex; flex-wrap:wrap; gap:12px 24px; margin:10px 0; }
.an-dist dl { margin:3px 0; display:grid; grid-template-columns:auto auto; gap:2px 12px; }
.an-dist dd { margin:0; text-align:right; font-variant-numeric:tabular-nums; }
.an figure { margin:0; }
.bars { display:flex; align-items:flex-end; gap:2px; height:40px; }
.bars span { width:10px; background:#000; min-height:1px; }
.md { max-width:760px; font-size:14px; }
.md h2 { font-size:18px; margin:4px 0 10px; }
.md h3 { font-size:15px; margin:26px 0 8px; border-top:1px solid var(--fg); padding-top:10px; }
.md h4 { font-size:14px; margin:20px 0 6px; }
.md p, .md li { line-height:1.5; }
.md ul, .md ol { padding-left:20px; }
.md .tw td { white-space:normal; text-align:left; }
.md code { background:var(--soft); padding:0 3px; font-size:12px; }
.pb { max-width:1100px; }
.pgrid { display:grid; grid-template-columns:repeat(auto-fill, minmax(150px, 1fr)); gap:12px; margin:8px 0 18px; max-width:1100px; }
.pcard { cursor:pointer; border:1px solid var(--line); padding:6px; background:#fff; }
.pcard.on { border-color:#000; outline:1px solid #000; }
.pthumb { position:relative; aspect-ratio:4/5; background:var(--soft); overflow:hidden; }
.pthumb img { width:100%; height:100%; object-fit:cover; display:block; }
.pthumb img.p2nd { position:absolute; right:4px; bottom:4px; width:40%; height:auto; aspect-ratio:4/5; border:2px solid #fff; }
.pcode { margin-top:6px; font-size:13px; display:flex; gap:6px; align-items:center; }
.pname { font-size:13px; margin-top:2px; }
.prole { font-size:11px; color:var(--muted); margin-top:2px; }
.st { font-size:10px; text-transform:uppercase; letter-spacing:.05em; padding:1px 5px; border:1px solid #000; }
.st.kesin { background:#000; color:#fff; }
.st.test { border-style:dashed; }
.st.durdu { border-color:#aaa; color:#888; text-decoration:line-through; }
.st.öneri { border-style:dotted; }
.pw { margin-left:auto; font-size:11px; font-weight:600; }
.pnone { position:absolute; inset:0; display:flex; align-items:center; justify-content:center; font-size:11px; color:var(--muted); }
.ppanel { grid-column:1 / -1; border:1px solid #000; padding:12px 14px; background:#fff; font-size:13px; line-height:1.5; }
.ppanel dl { display:grid; grid-template-columns:110px 1fr; gap:4px 12px; margin:10px 0; }
.ppanel dt { font-weight:600; }
.ppanel dd { margin:0; }
.ppanel dd ul, .ppanel dd ol { margin:4px 0 0; padding-left:18px; }
.ppanel dd li { margin:2px 0; }
.pex { display:flex; flex-wrap:wrap; gap:12px; }
.pexi { display:flex; gap:10px; align-items:flex-start; max-width:440px; }
.pexi img { width:72px; aspect-ratio:4/5; object-fit:cover; background:var(--soft); }
@media (max-width:520px) { .pgrid { grid-template-columns:repeat(2, minmax(0,1fr)); } .ppanel dl { grid-template-columns:1fr; } .ppanel dt { margin-top:6px; } }
.card .thumb { aspect-ratio:4/5; background:var(--soft); overflow:hidden; }
.card img { width:100%; height:100%; object-fit:contain; display:block; }
.fbar { display:flex; gap:12px; align-items:center; margin:0 0 12px; font-size:13px; }
.fbar select { font:inherit; padding:6px 8px; border:1px solid var(--line); background:#fff; }
.fprof { display:flex; gap:12px; align-items:center; margin:0 0 12px; font-size:14px; }
.fav { width:56px; height:56px; border-radius:50%; background:#000 url(thumbs/avatar.jpg) center/cover; border:1px solid var(--line); }
.fcount { color:var(--muted); font-size:13px; }
.fgrid { display:grid; grid-template-columns:repeat(3, 1fr); gap:2px; max-width:620px; }
.ft { position:relative; aspect-ratio:3/4; overflow:hidden; background:var(--soft); cursor:pointer; }
.ft img { width:100%; height:100%; object-fit:cover; display:block; }
.ft .fi { position:absolute; top:6px; right:6px; filter:drop-shadow(0 0 2px rgba(0,0,0,.6)); }
.ft .fd { position:absolute; left:4px; top:4px; font-size:10px; background:rgba(255,255,255,.85); padding:0 3px; }
.now-line { font-size:12px; color:var(--muted); margin:0 0 10px; }
.cal { display:grid; grid-template-columns:46px repeat(7, minmax(0,1fr)); gap:3px; }
.cal .hd { font-size:11px; font-weight:600; text-align:center; padding:4px 0; }
.cal .wk { font-size:11px; font-weight:600; line-height:1.2; padding:4px 2px; border-top:1px solid var(--line); }
.cal .wk span { display:block; font-weight:400; color:var(--muted); font-size:10px; }
.cal .wk.cur { background:#000; color:#fff; }
.cal .wk.cur span { color:#ccc; }
.cell { border:1px solid var(--line); min-height:64px; padding:2px; font-size:10px; line-height:1.2; overflow:hidden; background:#fff; }
.cell.off { background:var(--soft); border-color:var(--soft); color:#bbb; }
.cell .n { display:flex; justify-content:space-between; gap:2px; }
.cell .im { aspect-ratio:4/5; background:var(--soft); margin:2px 0; overflow:hidden; }
.cell .im img { width:100%; height:100%; object-fit:cover; display:block; }
.cell .k { font-weight:600; word-break:break-word; hyphens:auto; }
.cell .st { margin-top:1px; white-space:nowrap; }
.cell.post { cursor:pointer; }
.cell.past { opacity:.45; }
.cell.today { border:2px solid #000; }
.cell.next { border:2px solid #000; }
.cell .st.b { background:#000; color:#fff; padding:0 2px; display:inline-block; }
@media (min-width:700px) { .cal { grid-template-columns:80px repeat(7, minmax(0,1fr)); gap:6px; } .cell { font-size:12px; padding:4px; } .cal .wk { font-size:13px; } .cal .wk span { font-size:11px; } }
.card .d { font-size:12px; font-weight:600; margin-top:6px; }
.card .d.past { color:var(--muted); font-weight:400; }
.card .d.now { background:#000; color:#fff; display:inline-block; padding:0 5px; }
.card .t { font-size:13px; margin-top:6px; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
.card .k { font-size:11px; color:var(--muted); text-transform:uppercase; letter-spacing:.06em; }
.empty { color:var(--muted); padding:40px 0; }
dialog { border:0; padding:0; width:100%; max-width:760px; max-height:100dvh; margin:auto; }
dialog::backdrop { background:rgba(0,0,0,.6); }
.view { padding:16px; }
.view .top { display:flex; justify-content:space-between; gap:10px; align-items:flex-start; }
.view h2 { font-size:16px; margin:0; }
.view .path { font-size:12px; color:var(--muted); word-break:break-all; }
.close { border:1px solid var(--fg); background:var(--bg); padding:4px 10px; font:inherit; cursor:pointer; }
video { width:100%; max-height:70dvh; background:#000; display:block; margin:12px 0 8px; }
.slides { display:grid; grid-template-columns:repeat(auto-fill, minmax(140px, 1fr)); gap:8px; margin:12px 0; }
.slide img { width:100%; aspect-ratio:4/5; object-fit:contain; background:var(--soft); display:block; }
.slide .n { font-size:12px; color:var(--muted); display:flex; justify-content:space-between; margin-top:3px; }
.btns { display:flex; gap:8px; flex-wrap:wrap; margin:8px 0; }
.btn { border:1px solid var(--fg); background:var(--bg); color:var(--fg); padding:7px 12px; font:inherit;
  font-size:13px; cursor:pointer; text-decoration:none; display:inline-block; }
.btn.dark { background:var(--fg); color:var(--bg); }
.btn:disabled { opacity:.45; }
.text { margin:14px 0; }
.text .h { display:flex; justify-content:space-between; align-items:center; font-size:12px;
  text-transform:uppercase; letter-spacing:.06em; color:var(--muted); }
pre { white-space:pre-wrap; word-wrap:break-word; background:var(--soft); padding:10px; margin:6px 0 0;
  font:13px/1.5 ui-monospace, Menlo, Consolas, monospace; }
details summary { cursor:pointer; font-size:12px; text-transform:uppercase; letter-spacing:.06em; color:var(--muted); }
/* ---- plan badges, filters and the calendar link card ---- */
.pl { max-width:760px; }
.pl h2 { font-size:26px; line-height:1.1; margin:4px 0 8px; letter-spacing:-.01em; }
.pl p { font-size:15px; margin:0 0 12px; }
.pl .pl-go { font-size:16px; padding:12px 18px; margin:4px 0 14px; }
.pl h3 { font-size:13px; text-transform:uppercase; letter-spacing:.06em; margin:22px 0 8px; }
.pl .pl-last, .pl .pl-note { color:var(--muted); font-size:13px; }
.pl-row { display:grid; grid-template-columns:repeat(auto-fill, minmax(110px, 1fr)); gap:10px; }
.pl-t { color:inherit; text-decoration:none; font-size:12px; }
.pl-t .pl-im { display:block; aspect-ratio:4/5; background:var(--soft); overflow:hidden; margin-bottom:4px; }
.pl-t img { width:100%; height:100%; object-fit:cover; display:block; }
.pl-t b, .pl-t small { display:block; }
.pl-t small { color:var(--muted); overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
a.addb { text-decoration:none; color:inherit; }
.chip { border:1px solid var(--line); background:#fff; color:#000; padding:6px 10px; font:inherit; font-size:12px; cursor:pointer; white-space:nowrap; }
.chip.on { background:#000; color:#fff; border-color:#000; }
.chip[hidden] { display:none; }
.card .thumb { position:relative; }
.card .addb { position:absolute; top:5px; right:5px; z-index:3; width:32px; height:32px; border:1px solid #000; background:rgba(255,255,255,.92);
  font-size:20px; line-height:1; cursor:pointer; display:flex; align-items:center; justify-content:center; padding:0; }
.card .addb.in { background:#000; color:#fff; font-size:15px; }
.card .pb { position:absolute; left:5px; bottom:5px; z-index:2; background:#000; color:#fff; font-size:11px; padding:1px 6px; }
.card .pb.q { background:#fff; color:#000; border:1px solid #000; }
.card .pb.s { background:#eee; color:#555; }
.card .pb.miss { background:#c0392b; }
.hidn { grid-column:1 / -1; font-size:12px; color:var(--muted); }
.hidn a { color:inherit; }
.planrow { display:flex; flex-wrap:wrap; gap:8px; align-items:center; margin:8px 0 0; font-size:13px; }
@media (max-width:700px) {           /* phone: tabs in one scrolling row */
  #tabs { flex-wrap:nowrap; overflow-x:auto; -webkit-overflow-scrolling:touch; scrollbar-width:none; margin:0 -16px; padding:0 16px; }
  #tabs::-webkit-scrollbar { display:none; }
  #tabs .tab { flex:none; }
}
.toast { position:fixed; left:50%; bottom:20px; transform:translateX(-50%); background:var(--fg); color:var(--bg);
  padding:8px 14px; font-size:13px; opacity:0; transition:opacity .2s; pointer-events:none; z-index:20; }
.toast.on { opacity:1; }
</style>
<link rel="stylesheet" href="playbook-v2/layout.css?v=2">
</head>
<body>
<header>
  <h1>yigitozen.art · posts</h1>
  <div class="bar" id="tabs"></div>
  <div class="bar" style="margin-top:8px"><input type="search" id="q" placeholder="ara: eser adı, tür"><button class="chip" id="fPosted" type="button">Paylaşılanları gizle</button><button class="chip" id="fPlanned" type="button">Plandakileri gizle</button></div>
</header>
<main><div class="grid" id="grid"></div><div class="empty" id="empty" hidden>Sonuç yok.</div></main>
<dialog id="dlg"><div class="view" id="view"></div></dialog>

<div class="toast" id="toast"></div>
<script>
const DATA = __DATA__;
const GROUPS = __GROUPS__;
const TASKS = __TASKS__;
const AN = __ANALYTICS__;
const ANALIZ = __ANALIZ__;
const PLAYBOOK = __PLAYBOOK__;
const PLAYBOOK_V2 = __PLAYBOOK_V2__;
const SPECIAL = ["takvim", "feed", "analytics", "analiz", "playbook", "playbook-v2"];
const UNCOUNTED = ["analiz", "playbook", "playbook-v2"];
let group = GROUPS.some(([key]) => location.hash === "#" + key) ? location.hash.slice(1) : DATA.some(d => d.date) ? "takvim" : "all";
const $ = s => document.querySelector(s);
const esc = s => s.replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const MEDIA = __MEDIA__;
const LFS = __LFS__;
const url = (it, f) => f.endsWith(".mp4") && (MEDIA || it.vpath)
  ? (it.lfs ? LFS : MEDIA) + (it.vpath || it.path) + "/" + f
  : it.path + "/" + f;

function toast(m) { const t = $("#toast"); t.textContent = m; t.classList.add("on"); setTimeout(() => t.classList.remove("on"), 1600); }

const inGroup = (d, k) => (k === "all" && d.group !== "playbook") || (k === "takvim" || k === "feed" ? !!d.date : d.group === k || (d.collections || []).includes(k));
const today = new Date().toISOString().slice(0, 10);
const MONTHS = ["Oca", "Şub", "Mar", "Nis", "May", "Haz", "Tem", "Ağu", "Eyl", "Eki", "Kas", "Ara"];
const short = d => { const [y, m, g] = d.date.split("-"); return `${+g} ${MONTHS[+m - 1]} ${d.when.split(" ")[1] || ""}`; };
const longDate = iso => { const [y, m, g] = iso.split("-"); return `${+g} ${MONTHS[+m - 1]} ${y}`; };
const ICON_OK = '<svg viewBox="0 0 24 24" width="22" height="22"><path d="M4 12.5l5 5L20 6.5" fill="none" stroke="#1a9b3c" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/></svg>';

function tabs() {
  const all = [["all", "Hepsi"], ...GROUPS.filter(([k]) => k === "analytics" || UNCOUNTED.includes(k) || DATA.some(d => inGroup(d, k)))];
  const count = k => UNCOUNTED.includes(k) ? "" : k === "analytics" ? AN.posts.length
    : k === "takvim" ? (CAL.posts || []).filter(p => p.status !== "posted" && p.date >= todayIso()).length
    : DATA.filter(d => inGroup(d, k)).length;
  $("#tabs").innerHTML = all.map(([k, n]) =>
    `<button class="tab${k === group ? " on" : ""}" data-g="${k}">${esc(n)} <span style="opacity:.6">${count(k)}</span></button>`).join("");
  $("#tabs").querySelectorAll(".tab").forEach(b => b.onclick = () => {
    group = b.dataset.g;
    history.replaceState(null, "", location.pathname + location.search + (group === "takvim" ? "" : "#" + group));
    tabs(); grid();
  });
  const on = $("#tabs .tab.on"); if (on && $("#tabs").scrollWidth > $("#tabs").clientWidth) on.scrollIntoView({ block: "nearest", inline: "center" });
}

// Current Paris time from the internet; device clock as fallback.
let NOW = null, NOW_SRC = "cihaz";
function parisParts(d) {
  const f = new Intl.DateTimeFormat("en-CA", { timeZone: "Europe/Paris", year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit", hour12: false });
  const o = Object.fromEntries(f.formatToParts(d).map(p => [p.type, p.value]));
  return { date: `${o.year}-${o.month}-${o.day}`, hm: `${o.hour === "24" ? "00" : o.hour}:${o.minute}` };
}
function withTimeout(p, ms) { return Promise.race([p, new Promise((_, r) => setTimeout(() => r(new Error("timeout")), ms))]); }
async function netTime() {
  const tries = [
    fetch("https://worldtimeapi.org/api/timezone/Europe/Paris").then(r => r.json()).then(j => new Date(j.utc_datetime || j.datetime)),
    fetch("https://timeapi.io/api/time/current/zone?timeZone=Europe%2FParis").then(r => r.json()).then(j => new Date(j.dateTime + "Z").getTime() ? j : Promise.reject())
      .then(j => ({ paris: true, date: j.dateTime.slice(0, 10), hm: j.dateTime.slice(11, 16) })),
  ];
  try {
    const v = await withTimeout(Promise.any(tries), 5000);
    NOW = v instanceof Date ? parisParts(v) : v; NOW_SRC = "internet";
  } catch { NOW = parisParts(new Date()); NOW_SRC = "cihaz"; }
}
const DAYN = ["Pzt", "Sal", "Çrş", "Per", "Cum", "Cmt", "Paz"];
const addDays = (iso, n) => { const d = new Date(iso + "T12:00:00Z"); d.setUTCDate(d.getUTCDate() + n); return d.toISOString().slice(0, 10); };
const dayDiff = (a, b) => Math.round((new Date(b + "T12:00:00Z") - new Date(a + "T12:00:00Z")) / 864e5);
const KIND = { "reel-detay": "Reel detay", "reel-süreç": "Reel süreç", "reel-kayıt": "Reel kayıt", "reel-model": "Reel 3D", "reel-portfolyo": "Reel portf.", "reel-ışık": "Reel ışık", "tek": "Tek resim", "carousel-detay": "Car. detay", "carousel-editorial": "Car. edit.", "carousel-süreç": "Car. süreç" };
function status(d) {
  if (d.publishStatus === "posted" || (d.posted && !d.posted.other && d.date === d.posted.date))
    return ["past", "✓ paylaşıldı"];
  const now = NOW || parisParts(new Date());
  const diff = dayDiff(now.date, d.date);
  const time = (d.when.split(" ")[2] || "19:00");
  if (d.publishStatus === "ready" && !(d.posted && !d.posted.other))
    return ["today", diff === 0 ? "bugün · hazır" : "hazır · paylaşım bekliyor"];
  if (diff < 0 || (diff === 0 && now.hm >= time)) return ["past", "geçti"];
  if (diff === 0) return ["today", "bugün " + time];
  if (diff === 1) return ["", "yarın"];
  return ["", diff + " gün"];
}
// ===== Plan (read-only here) =====
// The calendar is edited on its own claude.ai page (PLAN_URL): drag and drop, queue, spares, past
// weeks, "posted"; every change saves there at once. calendar.json is its copy, synced by the agents
// (tools/plan_page.py pull); this site shows it as plan badges, checks and the Feed, and links to the page.
const PLAN_URL = "https://claude.ai/artifact/UBkdHBYk1Cd4Gp2vHtTjnR";
let CAL = __CAL__;
const GH_FILE = "https://api.github.com/repos/decentralize-dfw/insta.art/contents/.claude/instagram/calendar.json";
const GH_REF = "claude/friendly-feynman-0pciu5";
const VIEW_KEY = "insta_art_view";
const store = {
  get(k, d) { try { const v = localStorage.getItem(k); return v ? JSON.parse(v) : d; } catch { return d; } },
  set(k, v) { try { v == null ? localStorage.removeItem(k) : localStorage.setItem(k, JSON.stringify(v)); } catch {} } };
const VIEW = Object.assign({ hidePosted: false, hidePlanned: false }, store.get(VIEW_KEY, {}));
const saveView = () => store.set(VIEW_KEY, VIEW);
const byFolder = f => DATA.find(d => d.path === f && d.group !== "recordings");
const dowOf = iso => (new Date(iso + "T12:00:00Z").getUTCDay() + 6) % 7;
const dayLabel = iso => `${DAYN[dowOf(iso)]} ${+iso.slice(8)} ${MONTHS[+iso.slice(5, 7) - 1]}`;
const todayIso = () => (NOW || parisParts(new Date())).date;
const planLink = d => PLAN_URL + "#add-" + d.id;
const AN_POSTED = Object.fromEntries((AN.posts || []).filter(p => p.folder).map(p =>
  [p.folder, { date: p.date, url: p.url || "", video: p.video || "", other: p.same_file === false }]));
function where(f) {
  const p = (CAL.posts || []).find(x => x.folder === f);
  if (p) return p.status === "posted" ? { at: "posted", date: p.date, e: p } : p.date < todayIso() ? { at: "missed", date: p.date, e: p } : { at: "day", date: p.date, e: p };
  const qi = (CAL.queue || []).findIndex(x => x.folder === f);
  if (qi >= 0) return { at: "queue", i: qi, e: CAL.queue[qi] };
  if ((CAL.spare || []).includes(f)) return { at: "spare" };
  return null;
}
function whereText(f) {
  const w = where(f);
  if (!w) return "Takvimde yok";
  return w.at === "posted" ? "Paylaşıldı · " + dayLabel(w.date) : w.at === "missed" ? "Tarihi geçti · " + dayLabel(w.date)
    : w.at === "day" ? "Takvimde · " + dayLabel(w.date) + " " + (w.e.time || "19:00") : w.at === "queue" ? `Sırada · ${w.i + 1}.` : "Yedekte";
}
function planBadge(d) {
  const w = where(d.path);
  if (!w || w.at === "posted") return "";
  return w.at === "queue" ? `<span class="pb q">Sıra ${w.i + 1}</span>` : w.at === "spare" ? '<span class="pb s">Yedek</span>'
    : `<span class="pb${w.at === "missed" ? " miss" : ""}">${esc(dayLabel(w.date))}</span>`;
}
function applyPlan() {                                // calendar dates and checks on every post
  const by = Object.fromEntries((CAL.posts || []).map(p => [p.folder, p]));
  for (const d of DATA) {
    if (d.group === "recordings") continue;
    const c = by[d.path];
    d.date = c ? c.date : ""; d.when = c ? `${c.date} ${c.day} ${c.time || ""}`.trim() : "";
    d.note = c ? c.note || "" : ""; d.week = c ? c.week || 0 : 0; d.ckind = c ? c.kind || "" : "";
    d.cvideo = c ? c.video || "" : ""; d.publishStatus = c ? c.status || "" : "";
    const a = AN_POSTED[d.path];
    d.posted = c && c.status === "posted"
      ? { date: c.date, url: c.url || (a && a.url) || "", video: c.video || (a && a.video) || "", other: c.same_file === false || (c.same_file === undefined && !!(a && a.other)) }
      : a || null;
  }
}
async function refreshCal() {                         // the newest copy on GitHub (public, no key)
  try {
    const r = await fetch(`${GH_FILE}?ref=${encodeURIComponent(GH_REF)}`, { headers: { Accept: "application/vnd.github.raw+json" }, cache: "no-store" });
    if (!r.ok) return;
    const cal = await r.json();
    if (JSON.stringify(cal) !== JSON.stringify(CAL)) { CAL = cal; applyPlan(); tabs(); grid(); }
  } catch {}
}
function calendar() {
  const posted = (CAL.posts || []).filter(p => p.status === "posted").sort((a, b) => a.date.localeCompare(b.date));
  const last = posted[posted.length - 1];
  const next = (CAL.posts || []).filter(p => p.status !== "posted" && p.date >= todayIso()).sort((a, b) => a.date.localeCompare(b.date));
  const tile = p => { const it = byFolder(p.folder); return `<a class="pl-t" href="${esc(PLAN_URL)}" target="_blank" rel="noopener"><span class="pl-im">${it && it.thumb ? `<img loading="lazy" src="${esc(it.thumb)}" alt="">` : ""}</span><b>${esc(dayLabel(p.date))}</b><small>${esc(it ? it.title : p.folder)}</small></a>`; };
  $("#grid").className = "";
  $("#grid").innerHTML = `<div class="pl">
    <h2>Takvim kendi sayfasında</h2>
    <p>Sürükle bırak, sıra, yedekler, geçmiş haftalar ve "paylaşıldı" işareti orada. Her değişiklik anında kaydedilir; anahtar ya da kaydet düğmesi yok.</p>
    <a class="btn dark pl-go" href="${esc(PLAN_URL)}" target="_blank" rel="noopener">Takvimi aç ↗</a>
    ${last ? `<p class="pl-last">Son paylaşılan: <b>${esc(dayLabel(last.date))}</b> · ${esc((byFolder(last.folder) || {}).title || last.folder)} ✓</p>` : ""}
    ${next.length ? `<h3>Sıradaki paylaşımlar</h3><div class="pl-row">${next.slice(0, 6).map(tile).join("")}</div>` : ""}
    <p class="pl-note">Bu sitedeki takvim bilgileri (tarih, sıra, ✓) takvim sayfasının kopyasıdır; ajanlar çalıştıkça eşitlenir. Bir postu takvime eklemek için kartındaki + düğmesine bas.</p></div>`;
  $("#empty").hidden = true;
}
applyPlan();

// Feed: the profile grid as it will look on a chosen day, newest first,
// 3 columns of 3:4 tiles like Instagram (covers already carry the white frame).
let feedUntil = null, feedDates = true;
const ICON_REEL = '<svg viewBox="0 0 24 24" width="18" height="18"><path fill="#fff" d="M8 5v14l11-7z"/></svg>';
const ICON_CAR = '<svg viewBox="0 0 24 24" width="18" height="18"><rect x="7" y="3" width="14" height="14" rx="2" fill="none" stroke="#fff" stroke-width="2"/><rect x="3" y="7" width="14" height="14" rx="2" fill="#fff"/></svg>';
function feed() {
  const posts = DATA.filter(d => d.date).sort((a, b) => b.date.localeCompare(a.date));
  const now = NOW || parisParts(new Date());
  const days = [...new Set(posts.map(p => p.date))].sort();
  const weeks = [...new Set(posts.map(p => p.week))].sort((a, b) => a - b);
  if (!feedUntil) feedUntil = "all";
  const opts = [["now", `Bugün (${now.date.slice(8)} ${MONTHS[+now.date.slice(5, 7) - 1]})`],
    ...weeks.map(w => { const last = posts.filter(p => p.week === w).map(p => p.date).sort().pop();
      return [last, `Hafta ${w} sonu (${+last.slice(8)} ${MONTHS[+last.slice(5, 7) - 1]})`]; }),
    ["all", "Hepsi (planın tamamı)"]];
  const lim = feedUntil === "all" ? "9999" : feedUntil === "now" ? now.date : feedUntil;
  const shown = posts.filter(p => p.date < lim || (p.date === lim && (feedUntil !== "now" || now.hm >= "19:00")));
  const tile = p => {
    const ic = p.ckind.startsWith("reel") ? ICON_REEL : p.ckind.startsWith("carousel") ? ICON_CAR : "";
    return `<div class="ft" data-id="${p.id}"><img loading="lazy" src="${esc(p.thumb)}" alt="">
      ${ic ? `<span class="fi">${ic}</span>` : ""}${feedDates ? `<span class="fd">${esc(short(p))}</span>` : ""}</div>`;
  };
  $("#grid").className = "";
  $("#grid").innerHTML = `
    <div class="fbar"><select id="fsel">${opts.map(([v, n]) => `<option value="${v}"${v === feedUntil ? " selected" : ""}>${esc(n)}</option>`).join("")}</select>
      <label><input type="checkbox" id="fdt"${feedDates ? " checked" : ""}> tarihler</label></div>
    <div class="fprof"><div class="fav"></div><div><b>yigitozen.art</b><div class="fcount">${shown.length} gönderi</div></div></div>
    <div class="fgrid">${shown.map(tile).join("")}</div>
    ${shown.length ? "" : '<div class="empty">Bu tarihe kadar post yok.</div>'}`;
  $("#empty").hidden = true;
  $("#fsel").onchange = e => { feedUntil = e.target.value; feed(); };
  $("#fdt").onchange = e => { feedDates = e.target.checked; feed(); };
  $("#grid").querySelectorAll(".ft").forEach(c => c.onclick = () => open(DATA.find(d => d.id === c.dataset.id)));
}

// Analytics: every number shared so far (.claude/instagram/analytics.json).
const pc = v => v == null ? "–" : "%" + (v * 100).toFixed(1).replace(".", ",");
const nm = v => v == null ? "–" : String(v);
function phoneDetail(p) {
  const labels = {Men: "Erkek", Women: "Kadın", Feed: "Ana Sayfa", Profile: "Profil", Stories: "Stories", Explore: "Keşfet", "Reels tab": "Reels sekmesi"};
  const distribution = (title, values) => values && Object.keys(values).length
    ? `<div><b>${esc(title)}</b><dl>${Object.entries(values).map(([label, value]) =>
      `<dt>${esc(labels[label] || label)}</dt><dd>${pc(value)}</dd>`).join("")}</dl></div>`
    : "";
  const yesNo = value => value == null ? "–" : value ? "evet" : "hayır";
  const cards = p.card_likes && p.card_likes.length ? ` · kart beğenmeleri ${p.card_likes.join(" / ")}` : "";
  return `<details>
    <summary>${esc(longDate(p.date))} · ${esc(p.title)}</summary>
    <p>Ana hesap repost ${yesNo(p.main_repost)} · Ana hesap Story ${yesNo(p.main_story)}${p.music ? ` · ${esc(p.music)}` : ""}</p>
    <p>Gönderi üstünde ${nm(p.post_views)} görüntüleme ve ${nm(p.sends)} paylaşım · Insights paylaşımı ${esc(nm(p.shares_insights))}${cards}</p>
    <div class="an-dist">
      ${distribution("İzleyiciler", {"Takipçiler": p.views_followers, "Takipçi olmayanlar": p.views_nonfollower})}
      ${distribution("Yaş", p.age)}${distribution("Ülke", p.country)}
      ${distribution("Cinsiyet", p.gender)}${distribution("Görüntüleme kaynakları", p.sources)}
    </div>
    <p class="meta">${esc(p.note || "")}</p>
    <div class="rets">${p.views_graphs.map(g => `<figure><a href="${esc(g.file)}" target="_blank" rel="noopener"><img loading="lazy" src="${esc(g.file)}" alt="${esc(g.label)}"></a><figcaption>${esc(g.label)} · ${esc(g.time)}</figcaption></figure>`).join("")}</div>
  </details>`;
}
function analyticsView() {
  const ps = AN.posts.slice().sort((a, b) => b.date.localeCompare(a.date));
  const views = ps.map(p => p.views).sort((a, b) => a - b);
  const median = views.length % 2 ? views[(views.length - 1) / 2] : (views[views.length / 2 - 1] + views[views.length / 2]) / 2;
  const item = p => p.folder ? DATA.find(d => d.path === p.folder) : null;
  const name = p => { const it = item(p); return `${it && it.thumb ? `<img src="${esc(it.thumb)}" alt="">` : ""}${esc(p.title)}`; };
  const row = p => { const it = item(p); return it ? ` data-id="${it.id}"` : ""; };
  const TYPE = { reel: "Reel", carousel: "Carousel", tek: "Tek görsel" };
  const reels = ps.filter(p => p.type === "reel");
  const best = (arr, f, low) => { const v = arr.map(f).filter(x => x != null); return low ? Math.min(...v) : Math.max(...v); };
  const bSkip = best(reels, p => p.rates && p.rates.skip.v, true), bWatch = best(reels, p => p.avg_watch && p.duration ? p.avg_watch / p.duration : null);
  const vs = r => !r || !r.vs ? "" : r.vs.includes("düşük") ? " ↓" : r.vs.includes("yüksek") ? " ↑" : " =";
  const SRC = ["Stories", "Reels tab", "Feed", "Profile", "Explore"];
  const a = AN.account || {};
  let h = `<div class="an">
    <div class="meta">@${esc(a.handle || "")} · ${nm(a.followers)} takipçi · ${nm(a.following)} takip · ${nm(a.posts)} post · kontrol ${a.checked ? esc(longDate(a.checked)) : ""} · medyan görüntülenme ${nm(median)}</div>
    <div class="meta">Kaynak: ${AN.sources.map(s => esc(longDate(s.date) + ", " + s.what) + (s.file ? ` (<a href="${esc(s.file)}" download>xlsx</a>)` : "")).join(" · ")}. Satıra dokununca post açılır. Analiz: "Analytics analiz" sekmesi.</div>
    <h3>Postlar</h3>
    <div class="tw"><table><thead><tr><th>post</th><th>tarih</th><th class="l">tür</th><th>görüntülenme</th><th>kişi</th><th>× medyan</th><th>takipçi olmayan</th><th>beğeni</th><th>yorum</th><th>kayıt</th><th>paylaşım</th><th>yeniden paylaşım</th><th>profil ziyareti</th><th>link</th><th>takip</th></tr></thead><tbody>
    ${ps.map(p => `<tr${row(p)}><td>${name(p)}</td><td>${esc(longDate(p.date))}</td><td class="l">${esc(TYPE[p.type] || p.type)}</td><td>${nm(p.views)}</td><td>${nm(p.viewers)}</td><td>${(p.views / median).toFixed(2).replace(".", ",")}</td><td>${pc(p.views_nonfollower)}</td><td>${nm(p.likes)}</td><td>${nm(p.comments)}</td><td>${nm(p.saves)}</td><td>${nm(p.sends)}</td><td>${nm(p.reposts)}</td><td>${nm(p.profile_visits)}</td><td>${nm(p.link_taps)}</td><td><b>${nm(p.follows)}</b></td></tr>`).join("")}
    </tbody></table></div>
    <h3>Reels</h3>
    <div class="meta">Atlama: ilk 3 saniyede kaydıranlar. ↓ ↑ = Instagram'ın, hesabın tipik reel'ine göre karşılaştırması (atlamada ↓ iyi). Kalın: en iyi değer.</div>
    <div class="tw"><table><thead><tr><th>reel</th><th>süre</th><th>atlama</th><th>ort. izleme</th><th>izlenen pay</th><th>paylaşım oranı</th><th>beğeni oranı</th><th>kayıt oranı</th><th>yorum oranı</th><th>yeniden paylaşım oranı</th>${SRC.map(k => `<th>${k === "Reels tab" ? "Reels sekmesi" : k === "Profile" ? "Profil" : k}</th>`).join("")}</tr></thead><tbody>
    ${reels.map(p => { const r = p.rates || {}, w = p.avg_watch && p.duration ? p.avg_watch / p.duration : null;
      const cell = (x, b) => `<td>${b ? "<b>" : ""}${pc(x && x.v)}${vs(x)}${b ? "</b>" : ""}</td>`;
      return `<tr${row(p)}><td>${name(p)}</td><td>${nm(p.duration)} sn</td>${cell(r.skip, r.skip && r.skip.v === bSkip)}<td>${nm(p.avg_watch)} sn</td><td>${w === bWatch ? "<b>" : ""}${pc(w)}${w === bWatch ? "</b>" : ""}</td>${cell(r.share)}${cell(r.like)}${cell(r.save)}${cell(r.comment)}${cell(r.repost)}${SRC.map(k => `<td>${pc(p.sources && p.sources[k])}</td>`).join("")}</tr>`; }).join("")}
    </tbody></table></div>
    <h3>İzleyici tutma</h3>
    <div class="rets">${reels.filter(p => p.retention_img).map(p => `<div><a href="${esc(p.retention_img)}" target="_blank" rel="noopener"><img loading="lazy" src="${esc(p.retention_img)}" alt=""></a><div><b>${esc(p.title)}</b> · ${nm(p.duration)} sn · atlama ${pc(p.rates && p.rates.skip.v)}</div></div>`).join("")}</div>
    <h3>Gönderiler: nereden görüldü</h3>
    <div class="tw"><table><thead><tr><th>post</th><th>Feed</th><th>Stories</th><th>Profil</th><th>kart başına beğeni</th></tr></thead><tbody>
    ${ps.filter(p => p.type !== "reel").map(p => { const c = p.card_likes || [], mx = Math.max(1, ...c);
      return `<tr${row(p)}><td>${name(p)}</td><td>${pc(p.sources && p.sources.Feed)}</td><td>${pc(p.sources && p.sources.Stories)}</td><td>${pc(p.sources && p.sources.Profile)}</td><td>${c.length ? `<div class="bars" title="${c.join(" · ")}">${c.map(x => `<span style="height:${Math.round(x / mx * 100)}%"></span>`).join("")}</div>` : "–"}</td></tr>`; }).join("")}
    </tbody></table></div>
    <h3>Kitle</h3>
    <div class="tw"><table><thead><tr><th>post</th><th>Türkiye</th><th>Lüksemburg</th><th>Almanya</th><th>İtalya</th><th>İngiltere</th><th>25–34 yaş</th><th>35–44 yaş</th><th>erkek</th></tr></thead><tbody>
    ${ps.filter(p => p.country).map(p => `<tr${row(p)}><td>${name(p)}</td><td>${pc(p.country["Türkiye"])}</td><td>${pc(p.country.Luxembourg)}</td><td>${pc(p.country.Germany)}</td><td>${pc(p.country.Italy)}</td><td>${pc(p.country["United Kingdom"])}</td><td>${pc(p.age && p.age["25–34"])}</td><td>${pc(p.age && p.age["35–44"])}</td><td>${pc(p.gender && p.gender.Men)}</td></tr>`).join("")}
    </tbody></table></div>
    <h3>Telefon ekran kayıtları</h3>
    <div class="meta">Insights’ta “--” sayı gösterilmediğini belirtir. Gönderi üstündeki paylaşım sayacı ayrıca gösterilir.</div>
    ${ps.filter(p => p.views_graphs).map(phoneDetail).join("")}
    <div class="meta">${ps.filter(p => p.note && !p.views_graphs).map(p => `<div><b>${esc(p.title)}:</b> ${esc(p.note)}</div>`).join("")}</div>
  </div>`;
  $("#grid").className = "";
  $("#grid").innerHTML = h;
  $("#empty").hidden = true;
  $("#grid").querySelectorAll("tr[data-id]").forEach(r => r.onclick = () => open(DATA.find(d => d.id === r.dataset.id)));
}

// Playbook: every format as a card with an example; a tap opens its description under the row.
const STATUS = { "kesin": "kesin", "koşullu": "koşullu", "test": "test", "durdu": "durdu", "öneri": "öneri" };
const power = c => { const f = c.fields.find(([k]) => k === "Güç"); if (!f) return "";
  const m = f[1].match(/^(\d+,\d)\/10/) || f[1].match(/puanı \((\d+,\d)\)/); return m ? m[1] : "–"; };
function playbookView() {
  const byPath = p => DATA.find(d => d.path === p && d.group !== "recordings");
  const card = (c, si, ci) => {
    const ex = c.examples.map(e => byPath(e.path)).filter(Boolean);
    const th = ex.length && ex[0].thumb ? `<img loading="lazy" src="${esc(ex[0].thumb)}" alt="">` : `<div class="pnone">örnek yok</div>`;
    const pw = power(c);
    return `<div class="pcard" data-s="${si}" data-c="${ci}">
      <div class="pthumb">${th}${ex.length > 1 && ex[1].thumb ? `<img class="p2nd" loading="lazy" src="${esc(ex[1].thumb)}" alt="">` : ""}</div>
      <div class="pcode"><b>${esc(c.code)}</b> <span class="st ${esc(c.status)}">${esc(STATUS[c.status] || c.status)}</span>${pw ? `<span class="pw">güç ${esc(pw)}</span>` : ""}</div>
      <div class="pname">${esc(c.name)}</div>
      ${c.role ? `<div class="prole">${esc(c.role)}</div>` : ""}</div>`;
  };
  const panel = c => `<div class="ppanel">
      <div class="phead"><b>${esc(c.code)} · ${esc(c.name)}</b> <span class="st ${esc(c.status)}">${esc(c.status)}</span>${c.role ? ` · rol: ${esc(c.role)}` : ""}</div>
      <dl>${c.fields.map(([k, v]) => `<dt>${esc(k)}</dt><dd>${v}</dd>`).join("")}</dl>
      <div class="pex">${c.examples.map(e => { const it = byPath(e.path);
        return `<div class="pexi">${it && it.thumb ? `<img src="${esc(it.thumb)}" alt="">` : ""}<div><div class="path">${esc(e.path)}</div>
          ${e.note ? `<div>${esc(e.note)}</div>` : ""}${it ? `<button class="btn dark" data-open="${esc(it.id)}">Örneği aç</button>` : ""}</div></div>`; }).join("")}</div>
    </div>`;
  let h = `<div class="md pb">${PLAYBOOK.intro}</div>`;
  PLAYBOOK.sections.forEach((s, si) => {
    h += `<div class="md pb"><h3>${esc(s.title)}</h3>${s.intro}</div><div class="pgrid" data-s="${si}">${s.cards.map((c, ci) => card(c, si, ci)).join("")}</div>`;
  });
  h += `<div class="md pb">${PLAYBOOK.outro}</div>`;
  $("#grid").className = "";
  $("#grid").innerHTML = h;
  $("#empty").hidden = true;
  $("#grid").querySelectorAll(".pcard").forEach(el => el.onclick = () => {
    const prev = $("#grid").querySelector(".ppanel"), was = el.classList.contains("on");
    if (prev) prev.remove();
    $("#grid").querySelectorAll(".pcard.on").forEach(x => x.classList.remove("on"));
    if (was) return;
    el.classList.add("on");
    const c = PLAYBOOK.sections[+el.dataset.s].cards[+el.dataset.c];
    const row = [...el.parentNode.children].filter(x => x.classList.contains("pcard") && x.offsetTop === el.offsetTop);
    row[row.length - 1].insertAdjacentHTML("afterend", panel(c));
    const p = $("#grid").querySelector(".ppanel");
    p.querySelectorAll("[data-open]").forEach(b => b.onclick = e => { e.stopPropagation(); open(DATA.find(d => d.id === b.dataset.open)); });
    p.scrollIntoView({ block: "nearest", behavior: "smooth" });
  });
}

function playbookV2View() {
  const container = $("#grid");
  container.className = "";
  container.innerHTML = PLAYBOOK_V2;
  $("#empty").hidden = true;
  container.querySelectorAll("[data-format]").forEach(button => button.onclick = () => {
    document.getElementById(button.dataset.format).scrollIntoView({block: "start"});
  });
  container.querySelectorAll("video").forEach(video => video.onplay = () => {
    container.querySelectorAll("video").forEach(other => { if (other !== video) other.pause(); });
  });
  container.querySelectorAll("[data-seek]").forEach(button => button.onclick = () => {
    const video = button.closest("article").querySelector("video");
    video.currentTime = Number(button.dataset.seek);
  });
}

function grid() {
  const gridTab = !SPECIAL.includes(group);
  $("#q").style.display = gridTab ? "" : "none";
  $("#fPosted").hidden = !(gridTab || group === "takvim"); $("#fPlanned").hidden = !gridTab;
  $("#fPosted").classList.toggle("on", !!VIEW.hidePosted); $("#fPlanned").classList.toggle("on", !!VIEW.hidePlanned);
  if (group === "takvim") return calendar();
  if (group === "feed") return feed();
  if (group === "analytics") return analyticsView();
  if (group === "playbook") return playbookView();
  if (group === "playbook-v2") return playbookV2View();
  if (group === "analiz") { $("#grid").className = ""; $("#grid").innerHTML = `<div class="md">${ANALIZ}</div>`; $("#empty").hidden = true; return; }
  $("#grid").className = "grid";
  const q = $("#q").value.trim().toLowerCase();
  const found = DATA.filter(d => inGroup(d, group) &&
    (!q || (d.title + " " + d.kind + " " + d.path + " " + d.date).toLowerCase().includes(q)));
  const planned = d => { const w = where(d.path); return w && (w.at === "day" || w.at === "queue" || w.at === "missed"); };
  const items = found.filter(d => !(VIEW.hidePosted && d.posted) && !(VIEW.hidePlanned && planned(d)));
  const hidden = found.length - items.length;
  if (group === "single") items.sort((a, b) => (a.uploadedAt ?? 0) - (b.uploadedAt ?? 0));
  if (group === "all" || group === "editoryel") items.sort((a, b) => (b.uploadedAt ?? 0) - (a.uploadedAt ?? 0));
  $("#grid").innerHTML = (hidden ? `<div class="hidn">${hidden} post gizli (${[VIEW.hidePosted ? "paylaşılanlar" : "", VIEW.hidePlanned ? "plandakiler" : ""].filter(Boolean).join(", ")}) · <a href="#" id="showall">hepsini göster</a></div>` : "") + items.map(d => `
    <div class="card" data-id="${d.id}">
      ${d.posted ? (t => `<span class="ok" data-tip="${esc(t)}" title="${esc(t)}">${ICON_OK}</span>`)(`paylaşıldı ${longDate(d.posted.date)}${d.posted.other ? " (bu eser, başka bir dosya)" : ""}`) : ""}
      <div class="thumb">${d.thumb ? `<img loading="lazy" src="${esc(d.thumb)}" alt="${esc(d.assetAlt?.[d.cover] || d.title)}">` : ""}${d.group === "recordings" ? "" : planBadge(d)}
        ${d.group === "recordings" ? "" : `<a class="addb${where(d.path) ? " in" : ""}" href="${esc(planLink(d))}" target="_blank" rel="noopener" title="${where(d.path) ? "Takvimde aç" : "Takvime ekle"}">${where(d.path) ? "⋯" : "+"}</a>`}</div>
      ${d.date ? `<div class="d${d.date < today ? " past" : d.date === today ? " now" : ""}">${esc(short(d))}</div>` : ""}
      <div class="t">${esc(d.title)}</div>
      <div class="k">${esc(d.kind)}${d.slides.length > 1 ? " · " + d.slides.length : ""}</div>
    </div>`).join("");
  $("#empty").hidden = items.length > 0;
  $("#grid").querySelectorAll(".card").forEach(c => c.onclick = () => open(DATA.find(d => d.id === c.dataset.id)));
  $("#grid").querySelectorAll(".addb").forEach(b => b.onclick = e => e.stopPropagation());
  const sa = $("#showall"); if (sa) sa.onclick = e => { e.preventDefault(); VIEW.hidePosted = VIEW.hidePlanned = false; saveView(); grid(); };
}

// iOS Safari only opens the share sheet straight from a tap, so files are
// fetched as soon as a post is opened and the tap shares what is ready.
const cache = {};
const canShareFiles = !!(navigator.canShare && navigator.share);
function prep(it, f) {
  const u = url(it, f);
  if (!cache[u]) {
    cache[u] = fetch(u).then(r => r.blob()).then(b => {
      const type = f.endsWith(".mp4") ? "video/mp4" : (b.type || (f.endsWith(".png") ? "image/png" : "image/jpeg"));
      const file = new File([b], f, { type });
      cache[u].file = file; return file;
    });
  }
  return cache[u];
}
function download(it, files) {
  files.forEach(f => { const a = document.createElement("a"); a.href = url(it, f); a.download = f; document.body.appendChild(a); a.click(); a.remove(); });
}
function share(it, files) {
  if (!canShareFiles) { download(it, files); return; }
  const ready = files.map(f => (cache[url(it, f)] || {}).file);
  if (ready.every(Boolean)) {
    if (!navigator.canShare({ files: ready })) { download(it, files); return; }
    navigator.share({ files: ready }).catch(e => { if (e.name !== "AbortError") download(it, files); });
    return;
  }
  files.forEach(f => prep(it, f));
  toast("Hazırlanıyor, birazdan tekrar dokun");
}
function armButtons(it) {
  if (!canShareFiles) return;
  $("#view").querySelectorAll("[data-share]").forEach(b => {
    const files = JSON.parse(b.dataset.share);
    if (b.tagName !== "BUTTON") { files.forEach(f => prep(it, f)); return; }
    const label = b.textContent;
    b.disabled = true; b.textContent = "Hazırlanıyor…";
    Promise.all(files.map(f => prep(it, f)))
      .then(() => { b.disabled = false; b.textContent = label; })
      .catch(() => { b.disabled = false; b.textContent = label; });
  });
}

function textBlock(label, text, id) {
  if (!text) return "";
  return `<div class="text"><div class="h"><span>${label}</span><button class="btn" data-copy="${id}">Kopyala</button></div><pre id="${id}">${esc(text)}</pre></div>`;
}

function open(it) {
  const cov = f => (it.covers && it.covers[f]) || it.cover;
  const vids = it.cvideo && it.videos.includes(it.cvideo) ? [it.cvideo, ...it.videos.filter(f => f !== it.cvideo)] : it.videos;
  const v = vids.map(f => `
    ${vids.length > 1 ? `<div class="path" style="margin-top:12px"><b>${esc(f)}</b>${f === it.cvideo ? " · takvimde bu paylaşılır" : ""}${it.posted && f === it.posted.video ? " · paylaşılan" : ""}</div>` : ""}
    <video controls playsinline preload="none" aria-label="${esc(it.assetAlt?.[f] || it.title)}" poster="${cov(f) ? esc(url(it, cov(f))) : ""}" data-file="${esc(f)}"></video>
    <div class="btns">
      ${cov(f) ? `<button class="btn dark" data-share='${esc(JSON.stringify([f, cov(f)]))}'>Fotoğraflara kaydet (video + kapak)</button>` : ""}
      <button class="btn${cov(f) ? "" : " dark"}" data-share='${esc(JSON.stringify([f]))}'>Fotoğraflara kaydet (video)</button>
      <a class="btn" href="${esc(url(it, f))}" download="${esc(f)}">İndir (${esc(f)})</a>
      ${cov(f) ? `<a class="btn" href="${esc(url(it, cov(f)))}" download="${esc(cov(f))}">Kapak</a>` : ""}
    </div>`).join("");
  const mixed = it.kind === "carousel" && vids.length > 0 && it.slides.length > 0;
  const ordered = mixed ? [...vids, ...it.slides] : [];
  const bundle = mixed ? `<div class="btns"><button class="btn dark" data-share='${esc(JSON.stringify(ordered))}'>Fotoğraflara kaydet (${ordered.length} medya)</button></div>` : "";
  const s = it.slides.length ? `
    ${mixed ? "" : it.slides.length > 1 ? `<div class="btns"><button class="btn dark" data-share='${esc(JSON.stringify(it.slides))}'>Fotoğraflara kaydet (${it.slides.length} sayfa)</button></div>` : `<div class="btns"><button class="btn dark" data-share='${esc(JSON.stringify(it.slides))}'>Fotoğraflara kaydet</button></div>`}
    <div class="slides">${it.slides.map((f, i) => `
      <div class="slide"><a href="${esc(url(it, f))}" target="_blank" rel="noopener"><img loading="lazy" src="${esc(url(it, f))}" alt="${esc(it.assetAlt?.[f] || it.title)}"></a>
        <div class="n"><span>${i + 1 + (mixed ? vids.length : 0)}</span><span><a href="${esc(url(it, f))}" download="${esc(f)}">indir</a> · <a href="#" data-share='${esc(JSON.stringify([f]))}'>paylaş</a></span></div>
      </div>`).join("")}</div>` : "";
  $("#view").innerHTML = `
    <div class="top"><div><h2>${esc(it.title)}</h2><div class="path">${it.when ? esc(it.when) + " · " : ""}${esc(it.kind)} · ${esc(it.path)}</div>
      ${it.note ? `<div class="path">${esc(it.note)}</div>` : ""}
      ${it.group === "recordings" ? "" : `<div class="planrow" id="planrow" data-f="${esc(it.path)}"><span>${esc(whereText(it.path))}</span><a class="btn" id="planbtn" href="${esc(planLink(it))}" target="_blank" rel="noopener">${where(it.path) ? "Takvimde aç ↗" : "Takvime ekle ↗"}</a></div>`}
      ${it.posted ? `<div class="path" style="color:#1a9b3c">✓ paylaşıldı ${esc(longDate(it.posted.date))}${it.posted.other ? " (bu eser; paylaşılan dosya bu klasördeki değil)" : ""}${it.posted.url ? ` · <a href="${esc(it.posted.url)}" target="_blank" rel="noopener">Instagram'da aç</a>` : ""}</div>` : ""}</div>
      <button class="close" id="x">Kapat</button></div>
    ${bundle}${v}${s}
    ${(it.attachments || []).length ? `<div class="btns">${it.attachments.map(a => `<a class="btn" href="${esc(url(it, a.file))}" download="${esc(a.file)}">${esc(a.label)}</a>`).join("")}</div>` : ""}
    ${textBlock("Caption", it.caption, "t-cap")}
    ${textBlock("Alt text", it.alt, "t-alt")}
    ${it.notes ? `<details class="text"><summary>Notlar</summary><pre>${esc(it.notes)}</pre></details>` : ""}`;
  $("#x").onclick = () => $("#dlg").close();
  $("#view").querySelectorAll("[data-copy]").forEach(b => b.onclick = async () => {
    const t = document.getElementById(b.dataset.copy).textContent;
    try { await navigator.clipboard.writeText(t); toast("Kopyalandı"); }
    catch { const r = document.createRange(); r.selectNodeContents(document.getElementById(b.dataset.copy));
      const sel = getSelection(); sel.removeAllRanges(); sel.addRange(r); toast("Seçildi, kopyala"); }
  });
  $("#view").querySelectorAll("[data-share]").forEach(b => b.onclick = e => { e.preventDefault(); share(it, JSON.parse(b.dataset.share)); });
  armButtons(it);
  // raw.githubusercontent serves videos as octet-stream, which iPhone will not
  // play directly: fetch the file and play it from memory as video/mp4.
  $("#view").querySelectorAll("video[data-file]").forEach(v =>
    prep(it, v.dataset.file).then(file => { if (v.isConnected) v.src = URL.createObjectURL(file); }));
  $("#dlg").showModal();
  history.replaceState(null, "", "#" + it.id);
}

$("#dlg").addEventListener("close", () => { $("#view").querySelectorAll("video").forEach(v => v.pause()); history.replaceState(null, "", location.pathname + location.search + (group === "takvim" ? "" : "#" + group)); });
$("#dlg").addEventListener("click", e => { if (e.target.id === "dlg") $("#dlg").close(); });
$("#q").oninput = grid;
$("#fPosted").onclick = () => { VIEW.hidePosted = !VIEW.hidePosted; saveView(); grid(); };
$("#fPlanned").onclick = () => { VIEW.hidePlanned = !VIEW.hidePlanned; saveView(); grid(); };

tabs(); grid();
netTime().then(() => { if (group === "takvim") calendar(); if (group === "feed") feed(); });
refreshCal();
setInterval(() => netTime().then(() => { if (group === "takvim") calendar(); }), 10 * 60 * 1000);
if (location.hash) { const it = DATA.find(d => d.id === location.hash.slice(1)); if (it) open(it); }
</script>
</body>
</html>
"""


def render_page(data):
    an = analytics()
    an.setdefault("sources", [])
    page = PAGE.replace("__DATA__", json.dumps(data, ensure_ascii=False)) \
               .replace("__TASKS__", json.dumps(tasks(), ensure_ascii=False)) \
               .replace("__CAL__", json.dumps(cal_json(), ensure_ascii=False)) \
               .replace("__ANALYTICS__", json.dumps(an, ensure_ascii=False)) \
               .replace("__ANALIZ__", json.dumps(md(read(ANALIZ)), ensure_ascii=False)) \
               .replace("__PLAYBOOK__", json.dumps(playbook(), ensure_ascii=False)) \
               .replace("__PLAYBOOK_V2__", json.dumps(read(PLAYBOOK_V2), ensure_ascii=False)) \
               .replace("__GROUPS__", json.dumps(GROUPS, ensure_ascii=False)) \
               .replace("__MEDIA__", json.dumps(MEDIA_BASE)) \
               .replace("__LFS__", json.dumps(LFS_BASE))
    return page


def main():
    data = collect()
    open(os.path.join(REPO, "index.html"), "w", encoding="utf-8").write(render_page(data))
    print(f"index.html: {len(data)} items")


if __name__ == "__main__":
    main()
