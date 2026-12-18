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
    ("bodrum", "Bodrum Reels"),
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
NESTED = ("kopstal", "bodrum", "milan", "editorial", "single", "details", "process-carousel", "portfolio", "recordings", "montage",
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
        **({"coverVersion": spec["coverVersion"]} if spec.get("coverVersion") else {}),
        "title": title,
        "kind": kind,
        "videos": videos,
        **({"videoParts": spec["videoParts"]} if spec.get("videoParts") else {}),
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
    version = it.get("coverVersion")
    return "thumbs/" + name + ("?v=" + version if version else "")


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
/* ---- Takvim (k-): posting days wide, covers on their days, queue beside; phone: day list + bottom bar ---- */
:root { --ok:#178a45; --bad:#c8352c; --tape:#f6d64a; }
.chip { border:1px solid var(--line); background:#fff; color:#000; padding:6px 10px; font:inherit; font-size:12px; cursor:pointer; white-space:nowrap; }
.chip.on { background:#000; color:#fff; border-color:#000; }
.chip[hidden] { display:none; }
.card .thumb { position:relative; }
.card .addb { position:absolute; top:5px; right:5px; z-index:3; width:32px; height:32px; border:1px solid #000; background:rgba(255,255,255,.92);
  font-size:20px; line-height:1; cursor:pointer; display:flex; align-items:center; justify-content:center; padding:0; color:#000; }
.card .addb.in { background:#000; color:#fff; font-size:15px; }
.card .pb { position:absolute; left:5px; bottom:5px; z-index:2; background:#000; color:#fff; font-size:11px; padding:1px 6px; }
.card .pb.q { background:#fff; color:#000; border:1px solid #000; }
.card .pb.s { background:#eee; color:#555; }
.card .pb.miss { background:var(--bad); }
.hidn { grid-column:1 / -1; font-size:12px; color:var(--muted); }
.hidn a { color:inherit; }
.planrow { display:flex; flex-wrap:wrap; gap:8px; align-items:center; margin:8px 0 0; font-size:13px; }
.k-head { display:flex; flex-wrap:wrap; gap:8px 16px; align-items:center; justify-content:space-between; margin:0 0 12px; }
.k-hr { display:flex; flex-wrap:wrap; gap:6px; }
.k-hr .btn:disabled { opacity:.35; }
.k-stat { font-size:13px; color:var(--muted); display:flex; flex-wrap:wrap; gap:8px; align-items:center; }
.k-stat.k-s-ok { color:var(--ok); }
.k-stat.k-s-nokey, .k-stat.k-s-badkey, .k-stat.k-s-err { color:var(--bad); font-weight:600; }
.k-stat .btn { font-weight:400; }
.k-app { display:grid; grid-template-columns:minmax(0,1fr) 330px; gap:22px; align-items:start; }
.k-cal { min-width:0; }
.k-pastbar { display:flex; flex-wrap:wrap; gap:8px 14px; align-items:center; padding:10px 12px; border:1px dashed var(--line); margin-bottom:14px; font-size:13px; color:var(--muted); }
.k-pastbar b { color:var(--fg); font-weight:600; }
.k-wk { margin-bottom:18px; }
.k-wkh { display:flex; flex-wrap:wrap; gap:4px 12px; align-items:baseline; padding:8px 0 6px; border-top:2px solid var(--fg); }
.k-wkh b { font-size:17px; }
.k-rg, .k-cnt { color:var(--muted); font-size:13px; }
.k-cnt { margin-left:auto; font-variant-numeric:tabular-nums; }
.k-wn { font-size:13px; color:var(--bad); }
.k-wk.past .k-wkh { border-top-color:var(--line); }
.k-grid { display:grid; gap:6px; }
.k-d { background:#fff; border:1px solid var(--line); padding:6px; display:flex; flex-direction:column; gap:6px; min-height:150px; min-width:0; }
.k-d.off { background:var(--soft); border-color:transparent; }
.k-d.past { opacity:.72; }
.k-d.today { box-shadow:inset 0 4px 0 var(--tape); }
.k-d.k-over { outline:2px dashed var(--fg); outline-offset:-3px; }
.k-dh { display:flex; gap:6px; align-items:baseline; font-size:13px; color:var(--muted); }
.k-dn { font-size:16px; font-weight:600; color:var(--fg); font-variant-numeric:tabular-nums; }
.k-d.off .k-dn { color:var(--muted); font-weight:500; }
.k-tag { margin-left:auto; background:var(--tape); color:#141414; font-size:11px; font-weight:600; padding:1px 6px; }
.k-tile { display:flex; flex-direction:column; gap:3px; cursor:grab; user-select:none; -webkit-user-select:none; -webkit-touch-callout:none; min-width:0; }
.k-tile.posted { cursor:pointer; }
.k-im { position:relative; aspect-ratio:4/5; background:var(--soft); overflow:hidden; }
.k-im img { width:100%; height:100%; object-fit:cover; display:block; pointer-events:none; }
.k-tile.planned .k-im { box-shadow:0 0 0 1px var(--line); }
.k-tile.missed .k-im { box-shadow:0 0 0 2px var(--bad); }
.k-ok { position:absolute; top:5px; left:5px; width:22px; height:22px; border-radius:50%; background:var(--ok); color:#fff; font-size:13px; font-weight:700; display:flex; align-items:center; justify-content:center; }
.k-wdot { position:absolute; top:5px; right:5px; width:20px; height:20px; border-radius:50%; background:var(--bad); color:#fff; font-size:12px; font-weight:700; display:flex; align-items:center; justify-content:center; }
.k-qok { border:0; background:var(--bad); color:#fff; font:inherit; font-size:12px; font-weight:600; padding:6px 4px; width:100%; cursor:pointer; }
.k-nm { font-size:13px; font-weight:600; line-height:1.2; overflow:hidden; display:-webkit-box; -webkit-line-clamp:2; -webkit-box-orient:vertical; }
.k-kd { font-size:12px; color:var(--muted); }
.k-tile.posted .k-kd { color:var(--ok); }
.k-tile.missed .k-kd { color:var(--bad); }
.k-add { flex:1; min-height:70px; border:1px dashed var(--line); background:transparent; color:var(--muted); display:flex; align-items:center; justify-content:center; font:inherit; font-size:26px; font-weight:300; cursor:pointer; }
.k-add:hover { border-color:var(--fg); color:var(--fg); }
.k-more { display:flex; gap:8px; justify-content:center; margin:6px 0 20px; }
.k-side { position:sticky; top:calc(var(--hh, 120px) + 10px); max-height:calc(100dvh - var(--hh, 120px) - 20px); display:flex; flex-direction:column; border:1px solid var(--line); background:#fff; }
.k-tabs { display:grid; grid-template-columns:1fr 1fr 1.2fr; border-bottom:1px solid var(--line); }
.k-tab { border:0; background:transparent; padding:11px 6px; font:inherit; font-size:14px; font-weight:600; color:var(--muted); border-bottom:2px solid transparent; cursor:pointer; }
.k-tab.on { color:var(--fg); border-bottom-color:var(--fg); }
.k-tab.k-over { background:var(--soft); outline:2px dashed var(--fg); outline-offset:-3px; }
.k-bar { display:flex; flex-wrap:wrap; gap:6px; padding:10px; border-bottom:1px solid var(--line); }
.k-bar input, .k-in { flex:1 1 160px; width:100%; border:1px solid var(--line); background:#fff; padding:8px 10px; font:inherit; font-size:16px; min-height:38px; }
.k-hint { font-size:12px; color:var(--muted); padding:6px 10px 0; margin:0; }
.k-list { overflow-y:auto; padding:6px 10px 12px; display:flex; flex-direction:column; gap:4px; flex:1; }
.k-list.k-over { outline:2px dashed var(--fg); outline-offset:-4px; }
.k-list.k-insend { box-shadow:inset 0 -3px 0 var(--fg); }
.k-row { display:flex; gap:10px; align-items:center; padding:5px; border:1px solid transparent; background:#fff; cursor:grab; user-select:none; -webkit-user-select:none; -webkit-touch-callout:none; }
.k-row:hover { border-color:var(--line); }
.k-row.k-ins { box-shadow:0 -3px 0 var(--fg); }
.k-no { width:20px; text-align:right; font-size:12px; color:var(--muted); font-variant-numeric:tabular-nums; flex:none; }
.k-th { width:42px; height:52px; flex:none; background:var(--soft); overflow:hidden; }
.k-th img { width:100%; height:100%; object-fit:cover; display:block; pointer-events:none; }
.k-tx { flex:1; min-width:0; }
.k-tx b { display:block; font-size:14px; font-weight:600; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.k-tx small { display:block; font-size:12px; color:var(--muted); white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.k-badge { flex:none; font-size:11px; font-weight:600; padding:2px 6px; border:1px solid var(--line); white-space:nowrap; }
.k-badge.k-good { background:var(--ok); border-color:var(--ok); color:#fff; }
.k-badge.k-day { background:#000; border-color:#000; color:#fff; }
.k-empty { color:var(--muted); font-size:14px; padding:16px 4px; }
.k-mbar { display:none; }
.k-scrim { position:fixed; inset:0; background:rgba(0,0,0,.35); z-index:40; }
.k-msheet { position:fixed; left:0; right:0; bottom:0; z-index:41; max-height:82dvh; background:#fff; border-top:1px solid var(--line); display:flex; flex-direction:column; padding-bottom:env(safe-area-inset-bottom,0px); }
.k-drawer { position:fixed; top:0; right:0; bottom:0; width:min(440px,100%); background:#fff; border-left:1px solid var(--line); z-index:42; overflow-y:auto;
  padding:16px max(18px,env(safe-area-inset-right,0px)) calc(24px + env(safe-area-inset-bottom,0px)) 18px; box-shadow:-12px 0 30px rgba(0,0,0,.12); }
.k-dtop { display:flex; justify-content:space-between; align-items:center; gap:10px; margin-bottom:12px; }
.k-x { border:1px solid var(--line); background:#fff; width:40px; height:40px; font-size:20px; cursor:pointer; flex:none; }
.k-h2 { margin:0; font-size:20px; line-height:1.15; }
.k-dpost { display:grid; grid-template-columns:120px minmax(0,1fr); gap:14px; align-items:start; }
.k-dpost .k-im { width:120px; }
.k-dpost h2 { font-size:22px; line-height:1.1; margin:0; }
.k-meta { margin:6px 0 0; color:var(--muted); font-size:13px; overflow-wrap:anywhere; }
.k-where { margin:8px 0 0; font-weight:600; font-size:14px; }
.k-where.k-good { color:var(--ok); } .k-where.k-bad { color:var(--bad); }
.k-warnl { margin:8px 0 0; color:var(--bad); font-size:13px; }
.k-drawer h3 { font-size:13px; font-weight:600; margin:18px 0 8px; color:var(--muted); text-transform:none; letter-spacing:0; }
.k-big { display:block; width:100%; min-height:46px; font-size:15px; margin-top:12px; text-align:center; }
.k-big.k-good { background:var(--ok); border-color:var(--ok); color:#fff; }
.k-chips { display:grid; grid-template-columns:repeat(auto-fill,minmax(92px,1fr)); gap:6px; }
.k-dc { display:flex; gap:6px; align-items:center; border:1px solid var(--line); background:#fff; padding:5px; text-align:left; min-height:46px; font:inherit; cursor:pointer; }
.k-dc:hover { border-color:var(--fg); }
.k-dc img, .k-dc .k-e { width:24px; height:30px; object-fit:cover; flex:none; background:var(--soft); display:block; }
.k-dc b { display:block; font-size:13px; }
.k-dc small { display:block; font-size:11px; color:var(--muted); }
.k-dc.cur { border:2px solid var(--fg); }
.k-dc:disabled { opacity:.4; cursor:default; }
.k-acts { display:grid; grid-template-columns:1fr 1fr; gap:6px; }
.k-acts .btn { min-height:42px; }
.k-danger { color:var(--bad); border-color:var(--bad); }
.k-fld { display:block; font-size:13px; color:var(--muted); margin-top:12px; }
.k-fld input, .k-fld textarea { display:block; width:100%; margin-top:4px; border:1px solid var(--line); background:#fff; padding:9px 10px; font:inherit; font-size:16px; color:var(--fg); }
.k-steps { padding-left:20px; font-size:14px; } .k-steps li { margin:6px 0; }
.k-toast { position:fixed; left:50%; bottom:calc(20px + env(safe-area-inset-bottom,0px)); transform:translateX(-50%); z-index:60; display:flex; gap:12px; align-items:center;
  background:#000; color:#fff; padding:10px 14px; font-size:14px; max-width:calc(100vw - 32px); }
.k-toast button { border:1px solid #fff; background:transparent; color:#fff; padding:5px 10px; font:inherit; font-size:13px; cursor:pointer; }
.k-ghost { position:fixed; z-index:70; pointer-events:none; width:120px; opacity:.92; box-shadow:0 10px 26px rgba(0,0,0,.28); background:#fff; padding:4px; transform:rotate(-2deg); }
.k-ghost b { display:block; font-size:12px; margin-top:3px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.k-dragging { opacity:.35; }
[hidden] { display:none !important; }
@media (max-width:1000px) {
  .k-app { grid-template-columns:minmax(0,1fr); }
  .k-side { display:none; }
  body.k-on .k-mbar { display:grid; grid-template-columns:1fr 1fr 1.2fr; position:fixed; left:0; right:0; bottom:0; z-index:30; background:#fff; border-top:1px solid var(--line);
    padding:8px 12px calc(8px + env(safe-area-inset-bottom,0px)); gap:8px; }
  .k-mbar button { border:1px solid #000; background:#fff; min-height:42px; font:inherit; font-size:14px; font-weight:600; }
  body.k-on main { padding-bottom:90px; }
  .k-toast { bottom:calc(76px + env(safe-area-inset-bottom,0px)); }
}
@media (max-width:700px) {           /* phone: tabs in one scrolling row; the calendar as a list of days */
  #tabs { flex-wrap:nowrap; overflow-x:auto; -webkit-overflow-scrolling:touch; scrollbar-width:none; margin:0 -16px; padding:0 16px; }
  #tabs::-webkit-scrollbar { display:none; }
  #tabs .tab { flex:none; }
  .k-grid { display:flex !important; flex-direction:column; gap:4px; }
  .k-d { flex-direction:row; align-items:center; min-height:0; padding:6px 8px; gap:10px; }
  .k-d.off.vacant, .k-d.past.vacant { display:none; }
  .k-dh { flex-direction:column; align-items:flex-start; gap:0; width:54px; flex:none; }
  .k-tag { margin-left:0; margin-top:2px; }
  .k-tile { flex-direction:row; align-items:center; gap:10px; flex:1; }
  .k-tile .k-im { width:52px; flex:none; }
  .k-txt { flex:1; min-width:0; }
  .k-qok { width:auto; margin-left:auto; flex:none; padding:9px 10px; }
  .k-add { min-height:54px; font-size:15px; justify-content:flex-start; padding:0 12px; }
  .k-add span::after { content:" ekle"; }
  .k-dpost { grid-template-columns:88px minmax(0,1fr); } .k-dpost .k-im { width:88px; }
  .k-drawer { top:auto; left:0; width:100%; max-height:90dvh; border-left:0; border-top:1px solid var(--line); box-shadow:0 -12px 30px rgba(0,0,0,.15); }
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
<nav class="k-mbar" id="kmbar"><button data-m="queue">Sıra <span></span></button><button data-m="spare">Yedek</button><button data-m="all">Tüm postlar</button></nav>
<div class="k-scrim" id="kscrim" hidden></div>
<div class="k-msheet" id="kmsheet" hidden></div>
<aside class="k-drawer" id="kdrawer" hidden aria-label="Takvim"><div id="kdv"></div></aside>
<div class="k-toast" id="ktoast" hidden><span id="ktmsg"></span><button id="ktundo" hidden>Geri al</button></div>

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
  : it.path + "/" + f + (it.coverVersion && (f === it.cover || Object.values(it.covers || {}).includes(f))
    ? "?v=" + encodeURIComponent(it.coverVersion) : "");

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
// ===== Takvim: edited right here, saved to calendar.json on GitHub =====
// Each change shows at once and is written a moment later: the newest calendar.json is read, the
// change is applied on top of it (so edits made elsewhere meanwhile stay) and committed. A device
// saves with a GitHub key entered once; without one, changes wait on that device until it is given.
let CAL = __CAL__;
const GH_FILE = "https://api.github.com/repos/decentralize-dfw/insta.art/contents/.claude/instagram/calendar.json";
const GH_REF = "claude/friendly-feynman-0pciu5";
const TOKEN_KEY = "insta_art_gh_token", PENDING_KEY = "insta_art_plan_pending", VIEW_KEY = "insta_art_view";
const KEY_URL = "https://github.com/settings/personal-access-tokens/new?name=insta.art%20takvim&description=Finder%20takvimini%20kaydetmek%20icin&target_name=decentralize-dfw&expires_in=none&contents=write";
const store = {
  get(k, d) { try { const v = localStorage.getItem(k); return v ? JSON.parse(v) : d; } catch { return d; } },
  set(k, v) { try { v == null ? localStorage.removeItem(k) : localStorage.setItem(k, JSON.stringify(v)); } catch {} } };
const getToken = () => { try { return localStorage.getItem(TOKEN_KEY) || ""; } catch { return ""; } };
const setToken = t => { try { t ? localStorage.setItem(TOKEN_KEY, t) : localStorage.removeItem(TOKEN_KEY); } catch {} };
const VIEW = Object.assign({ hidePosted: false, hidePlanned: false, past: 0, more: 0, tab: "queue", sideHidePosted: true, sideHidePlanned: false }, store.get(VIEW_KEY, {}));
const saveView = () => store.set(VIEW_KEY, VIEW);
const b64dec = s => new TextDecoder().decode(Uint8Array.from(atob(s.replace(/\s/g, "")), c => c.charCodeAt(0)));
const b64enc = s => { const b = new TextEncoder().encode(s); let t = ""; for (let i = 0; i < b.length; i += 0x8000) t += String.fromCharCode(...b.subarray(i, i + 0x8000)); return btoa(t); };
const escA = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const KMON = MONTHS;
const pad2 = n => String(n).padStart(2, "0");
const todayIso = () => (NOW || parisParts(new Date())).date;
const kAdd = (s, n) => { const [y, m, d] = s.split("-").map(Number); const x = new Date(Date.UTC(y, m - 1, d + n)); return `${x.getUTCFullYear()}-${pad2(x.getUTCMonth() + 1)}-${pad2(x.getUTCDate())}`; };
const dowOf = s => { const [y, m, d] = s.split("-").map(Number); return (new Date(Date.UTC(y, m - 1, d)).getUTCDay() + 6) % 7; };
const mondayOf = s => kAdd(s, -dowOf(s));
const kDiff = (a, b) => { const p = s => { const [y, m, d] = s.split("-").map(Number); return Date.UTC(y, m - 1, d); }; return Math.round((p(b) - p(a)) / 864e5); };
const dayLabel = s => `${DAYN[dowOf(s)]} ${+s.slice(8)} ${KMON[+s.slice(5, 7) - 1]}`;
const dShort = s => `${DAYN[dowOf(s)]} ${+s.slice(8)}`;
const kRange = m => { const e = kAdd(m, 6); return `${+m.slice(8)}${m.slice(5, 7) === e.slice(5, 7) ? "" : " " + KMON[+m.slice(5, 7) - 1]} – ${+e.slice(8)} ${KMON[+e.slice(5, 7) - 1]}`; };
const SLOTS = () => CAL.days || ["Pzt", "Çrş", "Cum", "Cmt"];
const isSlot = s => SLOTS().includes(DAYN[dowOf(s)]);
const byFolder = f => DATA.find(d => d.path === f && d.group !== "recordings");
const AN_POSTED = Object.fromEntries((AN.posts || []).filter(p => p.folder).map(p =>
  [p.folder, { date: p.date, url: p.url || "", video: p.video || "", other: p.same_file === false }]));
const yearOf = d => { const m = (d.caption || "").split("\n")[1]; const y = m && m.match(/\b(19|20)\d{2}\b/); return y ? +y[0] : 0; };
const CATALOG = DATA.filter(d => d.group !== "recordings" && d.group !== "playbook");
function item(f) {
  const d = byFolder(f);
  return d ? { f, id: d.id, t: d.title, th: d.thumb || "", k: d.kind, y: yearOf(d), w: d.work || "", n: (d.slides || []).length, v: (d.videos || []).length > 0, ap: (AN_POSTED[f] || {}).date || "" }
    : { f, id: f.replace(/\//g, "-"), t: f.split("/").pop(), th: "", k: "", y: 0, w: "", n: 0, v: false, ap: "" };
}

// ---- calendar.json <-> one entry per post (at: day | posted | queue | spare) ----
const DATED = ["date", "day", "time", "week"];
const ORDER = ["date", "day", "time", "week", "kind", "folder", "work", "note", "video", "status", "url", "same_file"];
const ordered = e => Object.fromEntries(Object.keys(e).sort((a, b) => (ORDER.indexOf(a) + 1 || 99) - (ORDER.indexOf(b) + 1 || 99)).map(k => [k, e[k]]));
function toDocs(cal) {
  const m = new Map();
  for (const p of cal.posts || []) {
    const { day, week, status, ...r } = p;
    m.set(p.folder, { ...r, at: status === "posted" ? "posted" : "day", ...(status === "ready" ? { ready: true } : {}) });
  }
  (cal.queue || []).forEach((q, i) => { const { date, day, time, week, status, ...r } = q; m.set(q.folder, { ...r, at: "queue", order: (i + 1) * 1000, ...(status === "ready" ? { ready: true } : {}) }); });
  const notes = cal.spare_notes || {};
  (cal.spare || []).forEach((f, i) => m.set(f, { folder: f, at: "spare", order: (i + 1) * 1000, ...(notes[f] ? { note: notes[f] } : {}) }));
  return m;
}
function fromDocs(m, cal) {
  const w1 = cal.week1_monday || "2026-11-09";
  const posts = [], queue = [], spare = [], notes = {};
  for (const e of m.values()) {
    const { at, order, ready, t, ...r } = e;
    if (at === "day" || at === "posted") {
      const p = { ...r, day: DAYN[dowOf(r.date)], time: r.time != null ? r.time : (at === "day" ? "19:00" : ""), week: Math.floor(kDiff(w1, r.date) / 7) + 1 };
      if (at === "posted") p.status = "posted"; else if (ready) p.status = "ready";
      posts.push(ordered(p));
    } else if (at === "queue") {
      const { date, time, url, ...q } = r; if (ready) q.status = "ready";
      queue.push([order || 0, ordered(q)]);
    } else if (at === "spare") { spare.push([order || 0, r.folder]); if (r.note) notes[r.folder] = r.note; }
  }
  const out = { ...cal };
  out.posts = posts.sort((a, b) => a.date.localeCompare(b.date));
  out.queue = queue.sort((a, b) => a[0] - b[0]).map(x => x[1]);
  out.spare = spare.sort((a, b) => a[0] - b[0]).map(x => x[1]);
  out.spare_notes = notes;
  return out;
}
let DOCS = toDocs(CAL);
let PENDING = store.get(PENDING_KEY, []);           // changes not yet on GitHub: [{label, changes}]
let SAVE = { state: PENDING.length ? "wait" : "ok", at: "", err: "" }, saveTimer = 0, saving = false;
const UNDO = [];
function applyChanges(m, changes) { for (const c of changes) { if (c.data) m.set(c.f, { ...c.data, folder: c.f }); else m.delete(c.f); } }
if (PENDING.length) { PENDING.forEach(p => applyChanges(DOCS, p.changes)); CAL = fromDocs(DOCS, CAL); }

// ---- reading the plan ----
const all = () => [...DOCS.values()];
const entryOf = f => DOCS.get(f);
const onDay = s => all().filter(e => (e.at === "day" || e.at === "posted") && e.date === s).sort((a, b) => (a.at === "posted" ? 0 : 1) - (b.at === "posted" ? 0 : 1));
const queueL = () => all().filter(e => e.at === "queue").sort((a, b) => a.order - b.order);
const spareL = () => all().filter(e => e.at === "spare").sort((a, b) => a.order - b.order);
const kindOf = e => KIND[e.kind] || e.kind || KIND[guessKind(item(e.folder))] || "";
function guessKind(it) {
  const p = it.f || "";
  if (/light-study/.test(p)) return "reel-ışık";
  if (/footage/.test(p)) return "reel-kayıt";
  if (/-model$/.test(p)) return "reel-model";
  if (p.startsWith("posts/portfolio")) return "reel-portfolyo";
  if (it.v && it.k !== "carousel") return /process|stop-motion/.test(p) ? "reel-süreç" : "reel-detay";
  if (p.startsWith("posts/process-carousel")) return "carousel-süreç";
  if (p.startsWith("posts/editorial") || (p.startsWith("posts/milan") && it.n > 1)) return "carousel-editorial";
  return it.n > 1 ? "carousel-detay" : "tek";
}
function where(f) {
  const e = entryOf(f);
  if (!e) return null;
  if (e.at === "posted") return { at: "posted", date: e.date, e };
  if (e.at === "day") return { at: e.date < todayIso() ? "missed" : "day", date: e.date, e };
  if (e.at === "queue") return { at: "queue", i: queueL().indexOf(e), e };
  return { at: "spare", e };
}
function whereText(f) {
  const w = where(f), it = item(f);
  if (!w) return it.ap ? "Paylaşıldı · " + dayLabel(it.ap) : "Takvimde yok";
  return w.at === "posted" ? "Paylaşıldı · " + dayLabel(w.date) : w.at === "missed" ? dayLabel(w.date) + " günüydü, paylaşıldı mı?"
    : w.at === "day" ? "Takvimde · " + dayLabel(w.date) + " " + (w.e.time || "19:00") : w.at === "queue" ? `Sırada · ${w.i + 1}.` : "Yedekte";
}
function planBadge(d) {
  const w = where(d.path);
  if (!w || w.at === "posted") return "";
  return w.at === "queue" ? `<span class="pb q">Sıra ${w.i + 1}</span>` : w.at === "spare" ? '<span class="pb s">Yedek</span>'
    : `<span class="pb${w.at === "missed" ? " miss" : ""}">${esc(dayLabel(w.date))}</span>`;
}
function applyPlan() {                                // calendar dates and checks on every post (grid, Feed)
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
function warnings(weeks) {
  const w = { f: {}, wk: {} }, td = todayIso(), ds = all().filter(e => e.at === "day" || e.at === "posted");
  const key = e => e.work || item(e.folder).w || item(e.folder).t.toLowerCase();
  for (const a of ds) {
    if (a.at !== "day" || a.date < td) continue;
    const twin = ds.find(b => b !== a && key(b) === key(a) && Math.abs(kDiff(b.date, a.date)) <= 6);
    if (twin) w.f[a.folder] = `Aynı eser ${dayLabel(twin.date)} günü de var`;
  }
  for (const m of weeks) {
    const e = kAdd(m, 6), arch = ds.filter(x => x.date >= m && x.date <= e && item(x.folder).y && item(x.folder).y <= 2020);
    if (arch.length > 1) w.wk[m] = `${arch.length} arşiv eseri (haftada 1)`;
  }
  return w;
}

// ---- changing the plan: shown at once, saved a moment later ----
function act(label, changes, isUndo) {
  const undo = changes.map(c => ({ f: c.f, data: DOCS.get(c.f) ? { ...DOCS.get(c.f) } : null }));
  applyChanges(DOCS, changes);
  CAL = fromDocs(DOCS, CAL); applyPlan();
  PENDING.push({ label, changes }); store.set(PENDING_KEY, PENDING);
  if (!isUndo) { UNDO.push({ label, undo }); if (UNDO.length > 50) UNDO.shift(); }
  SAVE.state = "wait"; clearTimeout(saveTimer); saveTimer = setTimeout(flush, 1200);
  kRender(); kToast(isUndo ? "Geri alındı" : label, !isUndo);
}
function undo() { const u = UNDO.pop(); if (u) act("Geri al: " + u.label, u.undo, true); }
const base = f => { const e = entryOf(f); if (e) return { ...e }; const it = item(f), r = { folder: f, kind: guessKind(it) }; if (it.w) r.work = it.w; return r; };
const undated = e => { const { date, time, url, ...r } = e; return r; };
const firstOrder = () => { const q = queueL(); return q.length ? q[0].order - 1000 : 1000; };
const shortT = f => item(f).t.length > 28 ? item(f).t.slice(0, 27) + "…" : item(f).t;
function place(f, day) {
  if (day < todayIso()) return kToast("Geçmiş bir güne konmaz");
  const cur = entryOf(f);
  if (cur && cur.at === "day" && cur.date === day) return;
  const occ = onDay(day).find(e => e.at === "day" && e.folder !== f);
  const ch = [{ f, data: { ...undated(base(f)), at: "day", date: day, time: (cur && cur.time) || "19:00" } }];
  if (occ) {
    const o = undated(base(occ.folder));
    if (cur && cur.at === "day" && cur.date >= todayIso()) ch.push({ f: occ.folder, data: { ...o, at: "day", date: cur.date, time: occ.time || "19:00" } });
    else if (cur && cur.at === "queue") ch.push({ f: occ.folder, data: { ...o, at: "queue", order: cur.order } });
    else ch.push({ f: occ.folder, data: { ...o, at: "queue", order: firstOrder() } });
  }
  act(occ ? `${shortT(f)} ↔ ${shortT(occ.folder)} (${dayLabel(day)})` : `${shortT(f)} → ${dayLabel(day)}`, ch);
}
function toQueue(f, index) {
  const q = queueL().filter(e => e.folder !== f), i = Math.max(0, Math.min(index, q.length));
  const order = !q.length ? 1000 : i === 0 ? q[0].order - 1000 : i === q.length ? q[i - 1].order + 1000 : (q[i - 1].order + q[i].order) / 2;
  act(`${shortT(f)} → ${i === 0 ? "sıranın başı" : i === q.length ? "sıranın sonu" : "sırada " + (i + 1) + "."}`, [{ f, data: { ...undated(base(f)), at: "queue", order } }]);
}
function toSpare(f) { const s = spareL().filter(e => e.folder !== f); act(`${shortT(f)} → yedek`, [{ f, data: { ...undated(base(f)), at: "spare", order: (s.length ? s[s.length - 1].order : 0) + 1000 } }]); }
function unplan(f) { act(`${shortT(f)} takvimden çıkarıldı`, [{ f, data: null }]); }
function markPosted(f) { const c = entryOf(f), d = c && c.at === "day" && c.date <= todayIso() ? c.date : todayIso(); act(`${shortT(f)} paylaşıldı ✓ (${dayLabel(d)})`, [{ f, data: { ...base(f), at: "posted", date: d } }]); }
function markNotPosted(f) { act(`${shortT(f)} paylaşılmadı`, [{ f, data: { ...base(f), at: "day" } }]); }
function setField(f, k, v) { const e = base(f); if (v) e[k] = v; else delete e[k]; act(`${shortT(f)}: ${k === "time" ? "saat" : k === "url" ? "link" : "not"} kaydedildi`, [{ f, data: e }]); }
function fillEmpty() {
  const days = kWeeks().flatMap(m => [0, 1, 2, 3, 4, 5, 6].map(i => kAdd(m, i))).filter(d => d >= todayIso() && isSlot(d) && !onDay(d).length);
  const q = queueL(), ch = days.slice(0, q.length).map((d, i) => ({ f: q[i].folder, data: { ...undated(base(q[i].folder)), at: "day", date: d, time: "19:00" } }));
  if (!ch.length) return kToast("Doldurulacak boş gün ya da sırada post yok");
  act(`${ch.length} boş gün sıradan dolduruldu`, ch);
}

// ---- GitHub ----
async function ghGet(token) {
  const h = { Accept: "application/vnd.github+json" };
  if (token) h.Authorization = "Bearer " + token;
  const r = await fetch(`${GH_FILE}?ref=${encodeURIComponent(GH_REF)}`, { headers: h, cache: "no-store" });
  if (!r.ok) throw Object.assign(new Error("GitHub " + r.status), { status: r.status });
  const j = await r.json();
  return { sha: j.sha, cal: JSON.parse(b64dec(j.content)) };
}
async function flush() {
  clearTimeout(saveTimer);
  if (saving || !PENDING.length) return;
  const token = getToken();
  if (!token) { SAVE = { state: "nokey", at: "", err: "" }; kStatus(); return; }
  saving = true; SAVE.state = "saving"; kStatus();
  const batch = PENDING.slice();
  try {
    for (let attempt = 0; ; attempt++) {
      const { sha, cal } = await ghGet(token);
      const m = toDocs(cal); batch.forEach(p => applyChanges(m, p.changes));
      const out = fromDocs(m, cal);
      const msg = batch.length === 1 ? "Takvim: " + batch[0].label : `Takvim: ${batch.length} değişiklik (${batch.map(p => p.label).join("; ").slice(0, 200)})`;
      const r = await fetch(GH_FILE, { method: "PUT", headers: { Authorization: "Bearer " + token, Accept: "application/vnd.github+json", "Content-Type": "application/json" },
        body: JSON.stringify({ message: msg, content: b64enc(JSON.stringify(out, null, 1) + "\n"), sha, branch: GH_REF }) });
      if ((r.status === 409 || r.status === 422) && attempt < 3) continue;
      if ([401, 403, 404].includes(r.status)) throw Object.assign(new Error("anahtar geçersiz ya da yazma izni yok"), { status: r.status });
      if (!r.ok) throw Object.assign(new Error("GitHub " + r.status), { status: r.status });
      PENDING = PENDING.slice(batch.length); store.set(PENDING_KEY, PENDING);
      DOCS = toDocs(out); PENDING.forEach(p => applyChanges(DOCS, p.changes)); CAL = fromDocs(DOCS, out); applyPlan();
      const n = new Date(); SAVE = { state: PENDING.length ? "wait" : "ok", at: `${pad2(n.getHours())}:${pad2(n.getMinutes())}`, err: "" };
      saving = false; kRender();
      if (PENDING.length) saveTimer = setTimeout(flush, 600);
      return;
    }
  } catch (e) {
    saving = false;
    SAVE = { state: [401, 403, 404].includes(e.status) ? "badkey" : "err", at: "", err: e.message };
    kStatus();
    if (SAVE.state === "err") saveTimer = setTimeout(flush, 15000);
  }
}
async function refreshCal() {                         // the newest calendar.json (public, no key needed to read)
  if (saving) return;
  try {
    const { cal } = await ghGet(getToken());
    if (JSON.stringify(cal) === JSON.stringify(fromDocs(toDocs(CAL), CAL)) && !PENDING.length) return;
    DOCS = toDocs(cal); PENDING.forEach(p => applyChanges(DOCS, p.changes)); CAL = fromDocs(DOCS, cal); applyPlan();
    if (!kBusy()) { tabs(); grid(); }
  } catch {}
}
addEventListener("visibilitychange", () => { if (document.visibilityState === "visible") { refreshCal(); if (PENDING.length) flush(); } });
addEventListener("beforeunload", e => { if (PENDING.length && getToken()) { flush(); e.preventDefault(); e.returnValue = ""; } });

// ---- the Takvim tab ----
function kWeeks() {
  const td = todayIso(), m0 = mondayOf(td);
  const posted = all().filter(e => e.at === "posted").map(e => e.date).sort();
  const oldest = posted.length ? mondayOf(posted[0]) : m0;
  let first = kAdd(m0, -7 * VIEW.past); if (first < oldest) first = oldest;
  let last = mondayOf(kAdd(td, 27 + 7 * VIEW.more));
  const lp = all().filter(e => e.at === "day").map(e => e.date).sort().pop();
  if (lp && lp > kAdd(last, 6)) last = mondayOf(lp);
  const out = []; for (let m = first; m <= last; m = kAdd(m, 7)) out.push(m);
  return out;
}
const kBusy = () => !!kDrag || (document.activeElement && /INPUT|TEXTAREA/.test(document.activeElement.tagName) && document.activeElement.closest("#kdrawer"));
function kStatus() {
  const el = document.getElementById("kstat"); if (!el) return;
  const n = PENDING.length;
  el.className = "k-stat k-s-" + SAVE.state;
  el.innerHTML = SAVE.state === "saving" ? "Kaydediliyor…" : SAVE.state === "ok" ? (SAVE.at ? `Kaydedildi ✓ ${esc(SAVE.at)}` : "Güncel ✓")
    : SAVE.state === "wait" ? `${n} değişiklik kaydedilecek…`
    : SAVE.state === "nokey" ? `${n} değişiklik bu cihazda bekliyor · <button class="btn dark" data-key>Kaydetmek için anahtarı ekle</button>`
    : SAVE.state === "badkey" ? `Anahtar çalışmadı (${esc(SAVE.err)}) · <button class="btn dark" data-key>Anahtarı yenile</button>`
    : `Kaydedilemedi: ${esc(SAVE.err)} · <button class="btn" data-retry>Tekrar dene</button>`;
  const u = document.getElementById("kundo"); if (u) u.disabled = !UNDO.length;
}
function kRender() {
  if (group === "takvim" && !kBusy()) calendar(); else if (group === "takvim") kStatus(); else grid();
  tabs(); kSheetFill();
  if (kOpen) kDrawer();
}
function kTile(e, W) {
  const it = item(e.folder), st = e.at === "posted" ? "posted" : e.date < todayIso() ? "missed" : "planned";
  const k = st === "posted" ? "✓ paylaşıldı" : st === "missed" ? "paylaşıldı mı?" : kindOf(e) + " · " + (e.time || "19:00");
  return `<div class="k-tile ${st}" data-f="${esc(e.folder)}" tabindex="0" role="button" aria-label="${esc(it.t + ", " + k)}">
    <div class="k-im">${it.th ? `<img loading="lazy" src="${esc(it.th)}" alt="">` : ""}${st === "posted" ? '<span class="k-ok">✓</span>' : ""}${W.f[e.folder] ? `<span class="k-wdot" title="${esc(W.f[e.folder])}">!</span>` : ""}</div>
    <div class="k-txt"><div class="k-nm">${esc(it.t)}</div><div class="k-kd">${esc(k)}</div></div>
    ${st === "missed" ? '<button class="k-qok" data-ok title="Paylaşıldı olarak işaretle">✓ Paylaşıldı</button>' : ""}</div>`;
}
function calendar() {
  document.body.classList.add("k-on");
  const td = todayIso(), m0 = mondayOf(td), ws = kWeeks(), W = warnings(ws);
  const posted = all().filter(e => e.at === "posted").sort((a, b) => a.date.localeCompare(b.date));
  const lastP = posted[posted.length - 1], canOlder = posted.length && ws[0] > mondayOf(posted[0].date);
  const cols = DAYN.map(d => SLOTS().includes(d) ? "minmax(0,1.25fr)" : "minmax(0,.62fr)").join(" ");
  let h = `<div class="k-head"><div class="k-hl"><span id="kstat" class="k-stat"></span></div>
    <div class="k-hr"><button class="btn" id="ktoday">Bugün</button><button class="btn" id="kundo">Geri al</button><button class="btn" id="kfill">Boş günleri sıradan doldur</button></div></div>
    <div class="k-app"><section class="k-cal">
    <div class="k-pastbar">${lastP ? `<span>Son paylaşılan: <b>${esc(dayLabel(lastP.date))} · ${esc(item(lastP.folder).t)}</b> ✓</span>` : "<span>Henüz paylaşılan yok</span>"}
      ${canOlder ? '<button class="btn" id="kolder">Geçmiş haftaları göster</button>' : ""}${VIEW.past ? '<button class="btn" id="kpasthide">Geçmişi gizle</button>' : ""}</div>`;
  for (const m of ws) {
    const days = [0, 1, 2, 3, 4, 5, 6].map(i => kAdd(m, i));
    const name = m === m0 ? "Bu hafta" : m === kAdd(m0, 7) ? "Gelecek hafta" : m === kAdd(m0, -7) ? "Geçen hafta" : "";
    const slots = days.filter(d => isSlot(d) && d >= td), full = slots.filter(d => onDay(d).length);
    h += `<section class="k-wk${m < m0 ? " past" : ""}"${m === m0 ? ' id="kthis"' : ""}><header class="k-wkh"><b>${esc(name || kRange(m))}</b>${name ? `<span class="k-rg">${esc(kRange(m))}</span>` : ""}
      ${W.wk[m] ? `<span class="k-wn">${esc(W.wk[m])}</span>` : ""}${slots.length ? `<span class="k-cnt">${full.length}/${slots.length} dolu</span>` : ""}</header><div class="k-grid" style="grid-template-columns:${cols}">`;
    for (const d of days) {
      const past = d < td, slot = isSlot(d), es = onDay(d).filter(e => !(VIEW.hidePosted && e.at === "posted"));
      const cls = ["k-d", slot ? "slot" : "off", past ? "past" : "", d === td ? "today" : "", es.length ? "" : "vacant"].filter(Boolean).join(" ");
      const add = !past && slot && !es.some(e => e.at === "day") ? `<button class="k-add" data-pick="${d}" aria-label="${esc(dayLabel(d))} için post seç"><span>+</span></button>` : "";
      h += `<div class="${cls}" data-day="${d}"><div class="k-dh"><span>${DAYN[dowOf(d)]}</span><span class="k-dn">${+d.slice(8)}</span>${d === td ? '<span class="k-tag">bugün</span>' : ""}</div>${es.map(e => kTile(e, W)).join("")}${add}</div>`;
    }
    h += `</div></section>`;
  }
  h += `<div class="k-more"><button class="btn" id="kmore">+1 hafta daha</button>${VIEW.more ? '<button class="btn" id="kless">−1 hafta</button>' : ""}</div></section>
    <aside class="k-side" id="kside">${kSideHtml()}</aside></div>`;
  $("#grid").className = "";
  $("#grid").innerHTML = h;
  $("#empty").hidden = true;
  const on = (id, fn) => { const el = document.getElementById(id); if (el) el.onclick = fn; };
  on("kolder", () => { VIEW.past += 4; saveView(); calendar(); });
  on("kpasthide", () => { VIEW.past = 0; saveView(); calendar(); });
  on("kmore", () => { VIEW.more++; saveView(); calendar(); });
  on("kless", () => { VIEW.more = Math.max(0, VIEW.more - 1); saveView(); calendar(); });
  on("ktoday", () => { const w = document.getElementById("kthis"); if (w) { w.scrollIntoView({ block: "start" }); scrollBy(0, -document.querySelector("header").offsetHeight - 8); } });
  on("kundo", undo); on("kfill", fillEmpty);
  kSideBind(); kStatus(); kHeaderVar();
}
function kRow(f, i, extra, showBadge) {
  const it = item(f), w = where(f);
  const badge = showBadge ? (w ? (w.at === "posted" ? ["k-good", "✓ " + dShort(w.date)] : w.at === "day" || w.at === "missed" ? ["k-day", dShort(w.date)] : w.at === "queue" ? ["", "Sıra " + (w.i + 1)] : ["", "Yedek"]) : it.ap ? ["k-good", "✓ " + dShort(it.ap)] : null) : null;
  return `<div class="k-row" data-f="${esc(f)}" tabindex="0" role="button">${i ? `<span class="k-no">${i}</span>` : ""}
    <span class="k-th">${it.th ? `<img loading="lazy" src="${esc(it.th)}" alt="">` : ""}</span>
    <span class="k-tx"><b>${esc(it.t)}</b><small>${esc(extra || kindOf(entryOf(f) || { folder: f }))}</small></span>
    ${badge ? `<span class="k-badge ${badge[0]}">${esc(badge[1])}</span>` : ""}</div>`;
}
let kQuery = "", kPickQuery = "";
function kSideHtml() {
  return `<div class="k-tabs"><button class="k-tab${VIEW.tab === "queue" ? " on" : ""}" data-ktab="queue">Sıra <small>${queueL().length}</small></button>
    <button class="k-tab${VIEW.tab === "spare" ? " on" : ""}" data-ktab="spare">Yedek <small>${spareL().length}</small></button>
    <button class="k-tab${VIEW.tab === "all" ? " on" : ""}" data-ktab="all">Tüm postlar</button></div>
    ${VIEW.tab === "all" ? `<div class="k-bar"><input type="search" id="kq" placeholder="Post ara" value="${esc(kQuery)}" autocomplete="off">
      <button class="chip${VIEW.sideHidePosted ? " on" : ""}" id="khp">Paylaşılanları gizle</button><button class="chip${VIEW.sideHidePlanned ? " on" : ""}" id="khpl">Plandakileri gizle</button></div>` : ""}
    <p class="k-hint">${VIEW.tab === "queue" ? "Bir güne sürükle ya da dokunup gün seç. Sıra içinde de sürüklenir." : VIEW.tab === "spare" ? "Yedekteki postlar sıraya ya da bir güne sürüklenebilir." : "Takvime eklemek için dokun ya da bir güne sürükle."}</p>
    <div class="k-list ${VIEW.tab === "queue" ? "k-qlist" : VIEW.tab === "spare" ? "k-slist" : ""}" id="klist">${kListHtml()}</div>`;
}
function kListHtml() {
  if (VIEW.tab === "queue") return queueL().map((e, i) => kRow(e.folder, i + 1)).join("") || '<p class="k-empty">Sıra boş.</p>';
  if (VIEW.tab === "spare") return spareL().map(e => kRow(e.folder, 0, e.note || "")).join("") || '<p class="k-empty">Yedek yok.</p>';
  const q = kQuery.trim().toLowerCase();
  const list = CATALOG.filter(d => {
    if (q && !(d.title + " " + d.path).toLowerCase().includes(q)) return false;
    const e = entryOf(d.path);
    if (VIEW.sideHidePosted && ((e && e.at === "posted") || (!e && AN_POSTED[d.path]))) return false;
    if (VIEW.sideHidePlanned && e && (e.at === "day" || e.at === "queue")) return false;
    return true;
  });
  return list.slice(0, 300).map(d => kRow(d.path, 0, "", true)).join("") || '<p class="k-empty">Eşleşen post yok.</p>';
}
function kSideBind() {
  const s = document.getElementById("kside"); if (!s) return;
  const q = document.getElementById("kq");
  if (q) q.oninput = () => { kQuery = q.value; document.getElementById("klist").innerHTML = kListHtml(); };
  const hp = document.getElementById("khp"); if (hp) hp.onclick = () => { VIEW.sideHidePosted = !VIEW.sideHidePosted; saveView(); kSide(); };
  const hl = document.getElementById("khpl"); if (hl) hl.onclick = () => { VIEW.sideHidePlanned = !VIEW.sideHidePlanned; saveView(); kSide(); };
}
function kSide() { const s = document.getElementById("kside"); if (s) { s.innerHTML = kSideHtml(); kSideBind(); } const m = document.getElementById("kmbar"); if (m) m.querySelector("[data-m=queue] span").textContent = queueL().length; }
function kHeaderVar() { document.body.style.setProperty("--hh", document.querySelector("header").offsetHeight + "px"); }
addEventListener("resize", () => { if (group === "takvim") kHeaderVar(); });

// ---- the panel: one post, or what goes on an empty day ----
let kOpen = null;
function openPost(f) { kOpen = { f }; kDrawer(true); }
function openPick(day) { kOpen = { day }; kPickQuery = ""; kDrawer(true); }
function kClose() { kOpen = null; $("#kdrawer").hidden = true; $("#kscrim").hidden = true; document.body.classList.remove("k-sheet"); refreshPlanRow(); }
function upcoming(n) { const out = []; for (let d = todayIso(); out.length < n; d = kAdd(d, 1)) if (isSlot(d)) out.push(d); return out; }
function kDrawer(force) {
  if (!kOpen) return;
  const dv = $("#kdv"), el = document.activeElement;
  if (!force && el && dv.contains(el) && /INPUT|TEXTAREA/.test(el.tagName)) return;
  $("#kdrawer").hidden = false; $("#kscrim").hidden = false;
  if (kOpen.key) return kKeyPanel();
  if (kOpen.day) return kPick();
  const f = kOpen.f, it = item(f), e = entryOf(f), W = warnings(kWeeks());
  const posted = e && e.at === "posted", due = e && e.at === "day" && e.date <= todayIso(), wt = whereText(f);
  const cls = posted || (!e && it.ap) ? "k-good" : e && e.at === "day" && e.date < todayIso() ? "k-bad" : "";
  const chips = upcoming(16).map(d => {
    const occ = onDay(d).find(x => x.folder !== f), cur = e && e.at === "day" && e.date === d, done = onDay(d).some(x => x.at === "posted");
    return `<button class="k-dc${cur ? " cur" : ""}" data-day="${d}"${cur || done ? " disabled" : ""}>${occ && item(occ.folder).th ? `<img src="${esc(item(occ.folder).th)}" alt="">` : '<span class="k-e"></span>'}<span><b>${esc(dShort(d))}</b><small>${cur ? "burada" : done ? "paylaşıldı" : occ ? "yer değiştir" : "boş"}</small></span></button>`;
  }).join("");
  dv.innerHTML = `<div class="k-dtop"><span class="k-kd">${esc(kindOf(e || { folder: f }))}${it.y ? " · " + it.y : ""}</span><button class="k-x" data-kclose aria-label="Kapat">×</button></div>
    <div class="k-dpost"><div class="k-im">${it.th ? `<img src="${esc(it.th)}" alt="">` : ""}</div><div><h2>${esc(it.t)}</h2><p class="k-meta">${esc(f)}</p><p class="k-where ${cls}">${esc(wt)}</p>${W.f[f] ? `<p class="k-warnl">${esc(W.f[f])}</p>` : ""}</div></div>
    ${due ? '<button class="btn k-big k-good" data-a="post">✓ Paylaşıldı olarak işaretle</button>' : ""}
    ${posted ? '<button class="btn k-big" data-a="unpost">Paylaşılmadı, geri al</button>' : ""}
    ${posted ? "" : `<h3>${e && e.at === "day" ? "Başka güne taşı" : "Takvime koy"}</h3><div class="k-chips">${chips}</div>`}
    <h3>Sıra ve yedek</h3><div class="k-acts">
      <button class="btn" data-a="qhead">Sıranın başına</button><button class="btn" data-a="qend">Sıranın sonuna</button>
      <button class="btn" data-a="spare"${e && e.at === "spare" ? " disabled" : ""}>Yedeğe</button>${e ? '<button class="btn k-danger" data-a="unplan">Takvimden çıkar</button>' : ""}</div>
    ${e && !posted && !due ? '<button class="btn k-big" data-a="post">✓ Bugün paylaşıldı</button>' : ""}
    ${e && (e.at === "day") ? `<label class="k-fld">Saat<input type="time" id="kftime" value="${esc(e.time || "19:00")}"></label>` : ""}
    ${posted ? `<label class="k-fld">Instagram linki<input type="url" id="kfurl" placeholder="https://www.instagram.com/…" value="${esc(e.url || "")}"></label>` : ""}
    ${e ? `<label class="k-fld">Not<textarea id="kfnote" rows="3">${esc(e.note || "")}</textarea></label>` : ""}
    <button class="btn k-big" data-a="open">Postu aç</button>`;
  dv.querySelectorAll(".k-dc").forEach(b => b.onclick = () => place(f, b.dataset.day));
  dv.querySelectorAll("[data-a]").forEach(b => b.onclick = () => {
    const a = b.dataset.a;
    if (a === "post") markPosted(f); else if (a === "unpost") markNotPosted(f);
    else if (a === "qhead") toQueue(f, 0); else if (a === "qend") toQueue(f, 1e9);
    else if (a === "spare") toSpare(f); else if (a === "unplan") { unplan(f); kClose(); }
    else if (a === "open") { kClose(); const d = byFolder(f); if (d) open(d); }
  });
  const bind = (id, k) => { const x = document.getElementById(id); if (x) x.onchange = () => setField(f, k, x.value.trim()); };
  bind("kftime", "time"); bind("kfurl", "url"); bind("kfnote", "note");
}
function kPick() {
  const day = kOpen.day, q = kPickQuery.trim().toLowerCase();
  const m = f => !q || (item(f).t + " " + f).toLowerCase().includes(q);
  const qs = queueL().filter(e => m(e.folder)), ss = spareL().filter(e => m(e.folder));
  const others = q ? CATALOG.filter(d => !entryOf(d.path) && !AN_POSTED[d.path] && m(d.path)).slice(0, 40) : [];
  const dv = $("#kdv"), keep = document.activeElement && document.activeElement.id === "kpq";
  dv.innerHTML = `<div class="k-dtop"><h2 class="k-h2">${esc(dayLabel(day))}</h2><button class="k-x" data-kclose aria-label="Kapat">×</button></div>
    <p class="k-kd">Bu gün ne paylaşılsın? Dokun, o güne girsin.</p>
    <input type="search" id="kpq" class="k-in" placeholder="Bütün postlarda ara" value="${esc(kPickQuery)}" autocomplete="off">
    <h3>Sıradakiler</h3><div class="k-list">${qs.map(e => kRow(e.folder, queueL().indexOf(e) + 1)).join("") || '<p class="k-empty">Eşleşen yok.</p>'}</div>
    ${ss.length ? `<h3>Yedekler</h3><div class="k-list">${ss.map(e => kRow(e.folder, 0)).join("")}</div>` : ""}
    ${q ? `<h3>Takvimde olmayanlar</h3><div class="k-list">${others.map(d => kRow(d.path, 0)).join("") || '<p class="k-empty">Eşleşen yok.</p>'}</div>` : ""}`;
  dv.querySelectorAll(".k-row").forEach(r => r.onclick = () => { const f = r.dataset.f; kClose(); place(f, day); });
  const inp = $("#kpq");
  inp.oninput = () => { const p = inp.selectionStart; kPickQuery = inp.value; kPick(); const n = $("#kpq"); n.focus(); n.setSelectionRange(p, p); };
  if (keep) inp.focus();
}
function kKeyPanel() {
  const has = !!getToken();
  $("#kdv").innerHTML = `<div class="k-dtop"><h2 class="k-h2">Bu cihazda bir kez: GitHub anahtarı</h2><button class="k-x" data-kclose aria-label="Kapat">×</button></div>
    <p>Takvim değişikliklerini kaydetmek için her cihazda <b>bir kez</b> gerekiyor. Sonra bir daha sorulmaz; anahtar sadece bu tarayıcıda durur.</p>
    <a class="btn dark k-big" href="${KEY_URL}" target="_blank" rel="noopener">1 · GitHub'da anahtar oluştur ↗</a>
    <ol class="k-steps"><li>Açılan sayfada ad ve izin hazır gelir. <b>Repository access</b> kısmında <b>Only select repositories → insta.art</b> seç. (İzinlerde <b>Contents: Read and write</b> seçili olmalı.)</li>
      <li>En altta <b>Generate token</b>'a bas, çıkan anahtarı kopyala.</li><li>Aşağıya yapıştır, <b>Kaydet</b>.</li></ol>
    <input type="password" id="ktok" class="k-in" placeholder="github_pat_…" autocomplete="off">
    <button class="btn dark k-big" id="ktoksave">2 · Kaydet</button>
    ${has ? '<button class="btn k-big" id="ktokdel">Bu cihazdaki anahtarı sil</button>' : ""}
    <p class="k-kd" id="kkeymsg">${has ? "Bu cihazda bir anahtar kayıtlı." : ""}</p>`;
  $("#ktoksave").onclick = async () => {
    const v = $("#ktok").value.trim(); if (!v) return;
    $("#kkeymsg").textContent = "Deneniyor…";
    try { await ghGet(v); setToken(v); kClose(); kToast("Anahtar kaydedildi"); SAVE.state = PENDING.length ? "wait" : "ok"; flush(); kStatus(); }
    catch (e) { $("#kkeymsg").textContent = "Bu anahtarla GitHub'a ulaşılamadı (" + e.message + "). Kopyalarken eksik kalmış olabilir."; }
  };
  const del = document.getElementById("ktokdel"); if (del) del.onclick = () => { setToken(""); kClose(); kToast("Anahtar silindi"); };
}
let kToastT = 0;
function kToast(m, canUndo) {
  const t = $("#ktoast"); $("#ktmsg").textContent = m; $("#ktundo").hidden = !canUndo; t.hidden = false;
  clearTimeout(kToastT); kToastT = setTimeout(() => { t.hidden = true; }, canUndo ? 6000 : 2600);
}
function refreshPlanRow() {
  const r = document.getElementById("planrow"); if (!r) return;
  r.querySelector("span").textContent = whereText(r.dataset.f);
  r.querySelector("button").textContent = where(r.dataset.f) ? "Takvimde düzenle" : "Takvime ekle";
}

// ---- dragging: mouse at once, finger after a short press ----
let kDrag = null, kPress = null, kSuppress = false, kTimer = 0;
function kTarget(x, y) {
  const el = document.elementFromPoint(x, y);
  if (!el) return null;
  const tab = el.closest(".k-tab");
  if (tab && tab.dataset.ktab !== "all") return { to: tab.dataset.ktab, el: tab };
  const d = el.closest(".k-d[data-day]");
  if (d) return d.dataset.day < todayIso() || onDay(d.dataset.day).some(e => e.at === "posted") ? null : { to: "day", day: d.dataset.day, el: d };
  const list = el.closest("#klist");
  if (list) {
    if (VIEW.tab === "spare") return { to: "spare", el: list };
    if (VIEW.tab !== "queue") return null;
    const rows = [...list.querySelectorAll(".k-row")];
    let i = rows.findIndex(r => { const b = r.getBoundingClientRect(); return y < b.top + b.height / 2; });
    if (i < 0) i = rows.length;
    return { to: "queue", index: i, el: rows[i] || list, end: i === rows.length };
  }
  return null;
}
function kBegin(f, src, x, y) {
  const it = item(f), g = document.createElement("div"); g.className = "k-ghost";
  g.innerHTML = `<div class="k-im">${it.th ? `<img src="${esc(it.th)}" alt="">` : ""}</div><b>${esc(it.t)}</b>`;
  document.body.appendChild(g); src.classList.add("k-dragging");
  kDrag = { f, src, g, x, y, tgt: null, mark: null, raf: 0 };
  kMove(x, y);
  const top = document.querySelector("header").getBoundingClientRect().bottom;
  const tick = () => { if (!kDrag) return;
    if (kDrag.y < top + 50) scrollBy(0, -14); else if (kDrag.y > innerHeight - 70) scrollBy(0, 14);
    const L = document.getElementById("klist"); if (L) { const r = L.getBoundingClientRect(); if (kDrag.x > r.left && kDrag.x < r.right) { if (kDrag.y < r.top + 40 && kDrag.y > r.top - 10) L.scrollTop -= 10; else if (kDrag.y > r.bottom - 40 && kDrag.y < r.bottom + 10) L.scrollTop += 10; } }
    kMove(kDrag.x, kDrag.y); kDrag.raf = requestAnimationFrame(tick); };
  kDrag.raf = requestAnimationFrame(tick);
}
function kMove(x, y) {
  if (!kDrag) return;
  kDrag.x = x; kDrag.y = y; kDrag.g.style.left = x - 60 + "px"; kDrag.g.style.top = y - 70 + "px";
  const t = kTarget(x, y);
  if (kDrag.mark) kDrag.mark.classList.remove("k-over", "k-ins", "k-insend");
  kDrag.tgt = t; kDrag.mark = t ? t.el : null;
  if (kDrag.mark) kDrag.mark.classList.add(t.to === "queue" && t.index !== undefined ? (t.end ? "k-insend" : "k-ins") : "k-over");
}
function kEnd(ok) {
  if (!kDrag) return;
  const { f, src, g, tgt, mark, raf } = kDrag; kDrag = null;
  cancelAnimationFrame(raf); g.remove(); src.classList.remove("k-dragging"); if (mark) mark.classList.remove("k-over", "k-ins", "k-insend");
  if (ok && tgt) { if (tgt.to === "day") place(f, tgt.day); else if (tgt.to === "queue") toQueue(f, tgt.index === undefined ? 1e9 : tgt.index); else if (tgt.to === "spare") toSpare(f); }
  else kRender();
}
const kDraggable = el => el.closest(".k-tile:not(.posted), #grid .k-row");
document.addEventListener("pointerdown", e => {
  if (e.pointerType !== "mouse" || e.button !== 0 || group !== "takvim") return;
  const el = kDraggable(e.target); if (!el || e.target.closest("button")) return;
  kPress = { el, f: el.dataset.f, x: e.clientX, y: e.clientY };
});
document.addEventListener("pointermove", e => {
  if (e.pointerType !== "mouse") return;
  if (kDrag) return kMove(e.clientX, e.clientY);
  if (kPress && Math.hypot(e.clientX - kPress.x, e.clientY - kPress.y) > 6) { kBegin(kPress.f, kPress.el, e.clientX, e.clientY); kPress = null; e.preventDefault(); }
});
document.addEventListener("pointerup", e => { if (e.pointerType !== "mouse") return; if (kDrag) { kEnd(true); kSuppress = true; setTimeout(() => { kSuppress = false; }, 0); } kPress = null; });
document.addEventListener("touchstart", e => {
  if (group !== "takvim") return;
  const el = kDraggable(e.target); if (!el || e.target.closest("button") || e.touches.length > 1) return;
  const t = e.touches[0]; kPress = { el, f: el.dataset.f, x: t.clientX, y: t.clientY };
  clearTimeout(kTimer); kTimer = setTimeout(() => { if (kPress) { try { navigator.vibrate && navigator.vibrate(12); } catch {} kBegin(kPress.f, kPress.el, kPress.x, kPress.y); kPress = null; } }, 380);
}, { passive: true });
document.addEventListener("touchmove", e => {
  const t = e.touches[0];
  if (kDrag) { e.preventDefault(); kMove(t.clientX, t.clientY); return; }
  if (kPress && Math.hypot(t.clientX - kPress.x, t.clientY - kPress.y) > 10) { clearTimeout(kTimer); kPress = null; }
}, { passive: false });
document.addEventListener("touchend", e => { clearTimeout(kTimer); if (kDrag) { e.preventDefault(); kEnd(true); } kPress = null; });
document.addEventListener("touchcancel", () => { clearTimeout(kTimer); kEnd(false); kPress = null; });

// ---- clicks and keys ----
document.addEventListener("click", e => {
  if (kSuppress) return;
  const t = e.target;
  if (t.closest("[data-kclose]") || t.id === "kscrim") { kClose(); kSheet(false); return; }
  if (t.closest("[data-key]")) { kOpen = { key: true }; kDrawer(true); return; }
  if (t.closest("[data-retry]")) { flush(); return; }
  const ok = t.closest("[data-ok]"); if (ok) { markPosted(ok.closest(".k-tile").dataset.f); return; }
  const pick = t.closest("[data-pick]"); if (pick) return openPick(pick.dataset.pick);
  const tab = t.closest("[data-ktab]"); if (tab) { VIEW.tab = tab.dataset.ktab; saveView(); kSide(); kSheetFill(); return; }
  const mb = t.closest("[data-m]"); if (mb) { VIEW.tab = mb.dataset.m; saveView(); kSheet(true); return; }
  const card = t.closest(".k-tile, #grid .k-row, #kmsheet .k-row"); if (card) { kSheet(false); return openPost(card.dataset.f); }
  const add = t.closest(".addb"); if (add) { e.preventDefault(); e.stopPropagation(); return openPost(add.dataset.f); }
}, true);
document.addEventListener("keydown", e => {
  if (e.key === "Escape" && kOpen) { kClose(); kSheet(false); }
  if (e.key === "Enter" && e.target.matches && e.target.matches(".k-tile, .k-row")) openPost(e.target.dataset.f);
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "z" && group === "takvim" && !/INPUT|TEXTAREA/.test((document.activeElement || {}).tagName || "")) { e.preventDefault(); undo(); }
});
$("#ktundo").onclick = undo;
// phone: the queue, spares and all posts come up from the bottom bar
function kSheet(open) {
  const s = $("#kmsheet");
  if (!open) { s.hidden = true; if (!kOpen) $("#kscrim").hidden = true; return; }
  s.hidden = false; $("#kscrim").hidden = false; kSheetFill();
}
function kSheetFill() { const s = $("#kmsheet"); if (s.hidden) return; s.innerHTML = kSideHtml().replace('id="klist"', 'id="klist-m"'); kSideBindIn(s); }
function kSideBindIn(root) {
  const q = root.querySelector("#kq"); if (q) q.oninput = () => { kQuery = q.value; root.querySelector(".k-list").innerHTML = kListHtml(); };
  const hp = root.querySelector("#khp"); if (hp) hp.onclick = () => { VIEW.sideHidePosted = !VIEW.sideHidePosted; saveView(); kSheetFill(); };
  const hl = root.querySelector("#khpl"); if (hl) hl.onclick = () => { VIEW.sideHidePlanned = !VIEW.sideHidePlanned; saveView(); kSheetFill(); };
}
applyPlan();
setInterval(() => { if (!kBusy() && !saving) refreshCal(); }, 5 * 60 * 1000);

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
  document.body.classList.toggle("k-on", group === "takvim");
  if (group !== "takvim") { kSheet(false); }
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
        ${d.group === "recordings" ? "" : `<button class="addb${where(d.path) ? " in" : ""}" data-f="${esc(d.path)}" title="${where(d.path) ? "Takvimde düzenle" : "Takvime ekle"}">${where(d.path) ? "⋯" : "+"}</button>`}</div>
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
// Split archive files are reassembled once, in order, for playback, sharing and download.
async function archiveVideo(u, info) {
  const parts = new Array(info.count);
  let next = 0;
  async function worker() {
    while (next < parts.length) {
      const i = next++;
      const link = u + "." + String(i).padStart(3, "0");
      const expected = Math.min(info.chunkSize, info.size - i * info.chunkSize);
      for (let attempt = 0; ; attempt++) {
        try {
          const r = await fetch(link, attempt ? {cache:"reload"} : {});
          if (!r.ok) throw Error("HTTP " + r.status);
          const b = await r.blob();
          if (b.size !== expected) throw Error("Eksik video parçası");
          parts[i] = b;
          break;
        } catch (err) {
          if (attempt >= 2) throw err;
          await new Promise(resolve => setTimeout(resolve, 500 * (attempt + 1)));
        }
      }
    }
  }
  await Promise.all(Array.from({length: 5}, worker));
  return new Blob(parts, {type:"video/mp4"});
}
function prep(it, f) {
  const u = url(it, f);
  if (!cache[u]) {
    const info = MEDIA && it.videoParts?.[f];
    const request = info ? archiveVideo(u, info) : fetch(u).then(r => r.blob());
    cache[u] = request.then(b => {
      const type = f.endsWith(".mp4") ? "video/mp4" : (b.type || (f.endsWith(".png") ? "image/png" : "image/jpeg"));
      const file = new File([b], f, { type });
      cache[u].file = file; return file;
    }).catch(err => { delete cache[u]; throw err; });
  }
  return cache[u];
}
function download(it, files) {
  files.forEach(f => { const a = document.createElement("a"); a.href = cache[url(it, f)]?.objectURL || url(it, f); a.download = f; document.body.appendChild(a); a.click(); a.remove(); });
}
function share(it, files) {
  if (!canShareFiles && !it.videoParts) { download(it, files); return; }
  if (!canShareFiles) {
    if (files.every(f => !it.videoParts[f] || cache[url(it, f)]?.objectURL)) download(it, files);
    else toast("Video hazırlanıyor…");
    return;
  }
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
      ${it.group === "recordings" ? "" : `<div class="planrow" id="planrow" data-f="${esc(it.path)}"><span>${esc(whereText(it.path))}</span><button class="btn" id="planbtn">${where(it.path) ? "Takvimde düzenle" : "Takvime ekle"}</button></div>`}
      ${it.posted ? `<div class="path" style="color:#1a9b3c">✓ paylaşıldı ${esc(longDate(it.posted.date))}${it.posted.other ? " (bu eser; paylaşılan dosya bu klasördeki değil)" : ""}${it.posted.url ? ` · <a href="${esc(it.posted.url)}" target="_blank" rel="noopener">Instagram'da aç</a>` : ""}</div>` : ""}</div>
      <button class="close" id="x">Kapat</button></div>
    ${bundle}${v}${s}
    ${(it.attachments || []).length ? `<div class="btns">${it.attachments.map(a => `<a class="btn" href="${esc(url(it, a.file))}" download="${esc(a.file)}">${esc(a.label)}</a>`).join("")}</div>` : ""}
    ${textBlock("Caption", it.caption, "t-cap")}
    ${textBlock("Alt text", it.alt, "t-alt")}
    ${it.notes ? `<details class="text"><summary>Notlar</summary><pre>${esc(it.notes)}</pre></details>` : ""}`;
  $("#x").onclick = () => $("#dlg").close();
  if ($("#planbtn")) $("#planbtn").onclick = () => { $("#dlg").close(); openPost(it.path); };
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
  $("#view").querySelectorAll("video[data-file]").forEach(v => {
    const f = v.dataset.file;
    const link = it.videoParts?.[f] && v.nextElementSibling.querySelector("a[download]");
    if (link) { link.removeAttribute("href"); link.textContent = "Video hazırlanıyor…"; }
    prep(it, f).then(file => {
      if (!v.isConnected) return;
      const entry = cache[url(it, f)];
      if (!entry.objectURL) entry.objectURL = URL.createObjectURL(file);
      v.src = entry.objectURL;
      if (link) { link.href = v.src; link.textContent = "İndir (" + f + ")"; }
    }).catch(() => {
      if (!link || !v.isConnected) return;
      link.textContent = "Yeniden dene";
      link.href = "#";
      link.onclick = e => { e.preventDefault(); open(it); };
    });
  });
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
setInterval(() => netTime().then(() => { if (group === "takvim" && !kBusy() && !kOpen) calendar(); }), 10 * 60 * 1000);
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
