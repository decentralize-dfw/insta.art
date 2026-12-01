"""Examples for the playbook's new ideas (N1-N7, A5): natural sound effects tell each cut, no music.

    python3 tools/ideas.py <name> [<name> ...]      # names: see EXAMPLES at the bottom
    python3 tools/ideas.py all

Each example goes to posts/playbook/<folder>/: reel.mp4 (1080 x 1920, 60 fps) and cover.jpg,
or for a carousel 00.jpg, 01.jpg ... plus reel.mp4 as a swipe preview. No music: Yiğit adds it.
The sound is only natural effects placed on each cut, so the timing can be heard: a brush tapping the
canvas, a page turning, a canvas knocking against a wall (assets/sfx/, made with ElevenLabs sound generation). Whole paintings are never cropped; details fill the frame.
"""
import io, json, math, os, subprocess, sys, tempfile, wave

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import montage as M  # noqa: E402
import workposts  # noqa: E402

Image.MAX_IMAGE_PIXELS = None
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H, FPS = 1080, 1920, 60
CW, CH = 1080, 1350                      # carousel page
BEAT = 60 / 128                          # 128 BPM grid, like the montages
SFX = os.path.join(REPO, "assets", "sfx")
SR = 48000


# ---------- pictures ----------

def load(src):
    return M.load(src)


def crop_at(src, cx, cy, bw, w, h):
    """Crop of aspect w:h centred on (cx, cy) (fractions), bw = crop width as a share of the image width."""
    im = load(src)
    cwp = bw * im.width
    chp = cwp * h / w
    if chp > im.height:
        chp = im.height
        cwp = chp * w / h
    x0 = min(max(cx * im.width - cwp / 2, 0), im.width - cwp)
    y0 = min(max(cy * im.height - chp / 2, 0), im.height - chp)
    return im.resize((w, h), Image.LANCZOS, box=(x0, y0, x0 + cwp, y0 + chp))


def fit(src, w=W, h=H, trim=False, bg="white"):
    im = load(src)
    if trim:
        im = workposts.trim_margin(im)
    k = min(w / im.width, h / im.height)
    im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    out = Image.new("RGB", (w, h), bg)
    out.paste(im, ((w - im.width) // 2, (h - im.height) // 2))
    return out


def cover(src, w, h, pos=None, trim=False):
    return M.detail(src, w, h, pos, None, trim)


def view(src, cx, cy, vw, w=W, h=H):
    """The picture seen through a window vw pixels wide (in source pixels) centred on (cx, cy) in pixels;
    outside the picture is white (so the whole painting can sit fit at the start of a zoom)."""
    im = load(src)
    vh = vw * h / w
    x0, y0 = cx - vw / 2, cy - vh / 2
    k = w / vw
    ix0, iy0 = max(0, x0), max(0, y0)
    ix1, iy1 = min(im.width, x0 + vw), min(im.height, y0 + vh)
    out = Image.new("RGB", (w, h), "white")
    if ix1 > ix0 and iy1 > iy0:
        part = im.resize((max(1, round((ix1 - ix0) * k)), max(1, round((iy1 - iy0) * k))), Image.LANCZOS,
                         box=(ix0, iy0, ix1, iy1))
        out.paste(part, (round((ix0 - x0) * k), round((iy0 - y0) * k)))
    return out


# ---------- sound ----------

def sfx(name):
    w = wave.open(os.path.join(SFX, name + ".wav"))
    a = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, 2).astype(np.float32) / 32768
    return a


def mix(events, dur):
    """events: (time s, name, gain, at) - 'at' = seconds into the effect that should land on time."""
    out = np.zeros((int(dur * SR) + SR, 2), np.float32)
    for t, name, gain, at in events:
        a = sfx(name) * gain
        s = int(round((t - at) * SR))
        if s < 0:
            a, s = a[-s:], 0
        e = min(len(out), s + len(a))
        out[s:e] += a[: e - s]
    out = out[: int(dur * SR)]
    peak = np.abs(out).max() or 1
    if peak > 0.95:
        out *= 0.95 / peak
    return out


# ---------- writing ----------

class Reel:
    def __init__(self, folder):
        self.folder = os.path.join(REPO, folder)
        os.makedirs(self.folder, exist_ok=True)
        self.tmp = tempfile.mkdtemp()
        self.silent = os.path.join(self.tmp, "v.mp4")
        self.enc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                                     "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-an", "-c:v", "libx264",
                                     "-preset", "slow", "-crf", "17", "-pix_fmt", "yuv420p", self.silent],
                                    stdin=subprocess.PIPE)
        self.n = 0
        self.events = []
        self.first = None

    def hold(self, img, frames):
        if self.first is None:
            self.first = img
        data = img.tobytes()
        for _ in range(frames):
            self.enc.stdin.write(data)
        self.n += frames

    def frame(self, img):
        self.hold(img, 1)

    def t(self):
        return self.n / FPS

    def sound(self, name, gain=1.0, at=0.0, t=None):
        self.events.append((self.t() if t is None else t, name, gain, at))

    def close(self, cover_img=None):
        self.enc.stdin.close()
        if self.enc.wait():
            sys.exit("ffmpeg failed")
        dur = self.n / FPS
        a = (mix(self.events, dur) * 32767).astype(np.int16)
        wav = os.path.join(self.tmp, "a.wav")
        with wave.open(wav, "wb") as w:
            w.setnchannels(2)
            w.setsampwidth(2)
            w.setframerate(SR)
            w.writeframes(a.tobytes())
        out = os.path.join(self.folder, "reel.mp4")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", self.silent, "-i", wav, "-map", "0:v", "-map", "1:a",
                        "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-shortest", "-movflags", "+faststart", out],
                       check=True)
        (cover_img or self.first).save(os.path.join(self.folder, "cover.jpg"), quality=92)
        json.dump({"sound": "effects only, no music", "events": [[round(t, 3), n] for t, n, g, a in self.events]},
                  open(os.path.join(self.folder, "spec.json"), "w"), indent=1)
        print(f"{out}  {dur:.2f} s  {len(self.events)} effects")


def save_pages(folder, pages):
    d = os.path.join(REPO, folder)
    os.makedirs(d, exist_ok=True)
    for i, p in enumerate(pages):
        p.save(os.path.join(d, f"{i:02d}.jpg"), quality=94, subsampling=0)


def swipe_preview(folder, pages, show=1.1, slide=0.28, title=None):
    """A carousel as it is swiped: each page shown, then pushed left by the next, with a page-turn sound."""
    r = Reel(folder)
    top = (H - CH) // 2
    def on_white(p, x=0, nxt=None):
        fr = Image.new("RGB", (W, H), "white")
        fr.paste(p, (x, top))
        if nxt is not None:
            fr.paste(nxt, (x + W, top))
        d = ImageDraw.Draw(fr)
        n = len(pages)
        for k in range(n):                                   # page dots under the post, like the app
            cx = W // 2 + (k - (n - 1) / 2) * 22
            d.ellipse((cx - 4, top + CH + 30, cx + 4, top + CH + 38), fill="#000" if k == on_white.i else "#bbb")
        return fr
    for i, p in enumerate(pages):
        on_white.i = i
        r.hold(on_white(p), round(show * FPS))
        if i + 1 < len(pages):
            r.sound("pageturn", 5.0, 0.2)
            m = round(slide * FPS)
            for k in range(1, m + 1):
                e = 1 - (1 - k / m) ** 3
                r.frame(on_white(p, -round(e * W), pages[i + 1]))
    r.hold(r.first, 1)
    r.close(cover_img=None)
    pages[0].save(os.path.join(REPO, folder, "cover.jpg"), quality=92)


# ---------- the examples ----------

def src(slug, name=None):
    m, d = M.details_of(slug)
    return m if name is None else M.by_name(d, name)


def aligned(src, cx, cy, d, D, w=W, h=H, ty=0.5):
    """Crop so the form at (cx, cy) (fractions) with size d (source px) lands at (w/2, ty*h) with size D (px).
    Returns the image and how far (screen px) the form had to move off that spot to stay inside the picture."""
    im = load(src)
    ww = w / D * d
    wh = ww * h / w
    x0, y0 = cx * im.width - ww / 2, cy * im.height - ty * wh
    sx = min(max(x0, 0), im.width - ww) - x0
    sy = min(max(y0, 0), im.height - wh) - y0
    x0, y0 = x0 + sx, y0 + sy
    img = im.resize((w, h), Image.LANCZOS, box=(x0, y0, x0 + ww, y0 + wh))
    return img, (round(-sx * w / ww), round(-sy * w / ww)), round(ww)


# measured on gridded views (1 Dec): centre (fraction of the photo) and size of the eye in photo pixels
EYES2 = [   # photo, centre x, centre y (fractions), eye size (photo px), size on screen (px), painting
    (src("duality-of-the-angelic-summarization", "duality-of-the-angelic-summarization-detail-11"), 0.334, 0.554, 933, 600,
     "duality-of-the-angelic-summarization"),
    (src("gxd-is-afk-we-banned-it", "IMG_6743"), 0.545, 0.367, 414, 520, "gxd-is-afk-we-banned-it"),
    (src("kreatine-klaude-kettlebell", "kreatine-klaude-kettlebell-detail-11"), 0.44, 0.43, 778, 520, "kreatine-klaude-kettlebell"),
    (src("kreatine-klaude-kettlebell", "kreatine-klaude-kettlebell-detail-08"), 0.415, 0.645, 667, 520, "kreatine-klaude-kettlebell"),
]
# form chain (1 Dec, second version): one brush gesture only, the loop stroke: the brush goes round once and
# leaves a ring of paint around a centre. Measured on gridded views and checked with an ellipse overlay:
# centre (fractions of the photo), outer width and height of the loop (photo px). Neighbours are never the same painting.
LOOPS = [
    (src("wings-of-abyss", "wings-of-abyss-detail-05"), 0.482, 0.385, 1150, 1700, "wings of abyss: white loop on blue"),
    (src("cellular-spleens", "cellular-spleens-detail-02"), 0.525, 0.47, 960, 960, "cellular spleens: grey loop round a red eye"),
    (src("kreatine-klaude-kettlebell", "kreatine-klaude-kettlebell-detail-11"), 0.445, 0.433, 1000, 1000, "kreatine: white loop round a black ring"),
    (src("cellular-spleens", "cellular-spleens-detail-02"), 0.652, 0.686, 860, 860, "cellular spleens: white loop round green"),
    (src("portal-ticino"), 0.497, 0.455, 1630, 2030, "portal ticino: pink loop on black"),
]
LOOP_D, LOOP_Y = 1040, 0.42      # loop size on screen (mean of width and height) and its height on screen (share of 1920)


def eye_loop():
    """Göz döngüsü (one-off): six eyes, each at the same place and size, one per beat; the reel loops."""
    r = Reel("posts/playbook/n1-goz-turu")
    beat = round(BEAT * FPS)
    for cycle in range(3):
        for s, cx, cy, d, D, _ in EYES2:
            img, off, ww = aligned(s, cx, cy, d, D)
            if cycle == 0:
                print("eye", os.path.basename(s), "offset", off, "window", ww)
            r.sound("brushtap", 1.3, 0.136)
            r.hold(img, beat)
    r.close()


def circle_chain():
    """N2 · Form zinciri: one brush gesture (the loop) from different paintings, always at the same place and size;
    a new painting on every beat, a brush tap on every cut. Ends on the frame it started from, so it loops."""
    r = Reel("posts/playbook/n2-form-zinciri")
    beat = round(BEAT * FPS)
    for cycle in range(2):
        for s, cx, cy, w, h, name in LOOPS:
            img, off, ww = aligned(s, cx, cy, (w + h) / 2, LOOP_D, ty=LOOP_Y)
            if cycle == 0:
                print("loop", name, "offset", off, "scale", round(W / ww, 2))
            r.sound("brushtap", 1.3, 0.136)
            r.hold(img, beat)
    r.close()


V4 = "posts/montage/virgil-barricade-studio/reel.mp4"   # approved Virgil V4: its studio shot is the only real-scale footage


def v4_frames(t0, t1):
    """Frames of the V4 reel from t0 to t1 (s), as raw RGB bytes."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t0:.4f}", "-i", os.path.join(REPO, V4), "-frames:v",
                          str(round((t1 - t0) * FPS)), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True, check=True).stdout
    return [raw[i:i + W * H * 3] for i in range(0, len(raw), W * H * 3)]


def real_scale():
    """N3 · Gerçek ölçek: the face, pulled back to the whole painting, then the painting leaning on the studio wall
    (the V4 studio shot, joined on the same frame). A wooden knock when the canvas meets the wall."""
    r = Reel("posts/playbook/n3-gercek-olcek")
    im = load(src("virgil-on-virtual-cage-final-final-finalv9"))
    levels = [im]                                            # half-size copies, so every frame is drawn from enough pixels
    while levels[-1].width > 1200:
        levels.append(levels[-1].resize((levels[-1].width // 2, levels[-1].height // 2), Image.LANCZOS))
    s1 = 1000 / im.width                                     # the whole painting as V4 shows it: 1000 px wide at (40, 335)
    p1 = (-40 / s1, -335 / s1)
    face = (0.46 * im.width, 0.30 * im.height)               # the white-wigged face, filling the screen
    s0 = W / (0.24 * im.width)
    p0 = (face[0] - W / 2 / s0, face[1] - H / 2 / s0)
    q = [(s0 * a - s1 * b) / (s0 - s1) for a, b in zip(p0, p1)]   # the point that stays still: a pure pull-back
    sq = [s0 * (qq - pp) for qq, pp in zip(q, p0)]

    def at(s):
        f = 1
        while (f * 2).bit_length() <= len(levels) and s * f * 2 <= 1:
            f *= 2
        lv = levels[f.bit_length() - 1]
        x0, y0 = [(qq - ss / s) / f for qq, ss in zip(q, sq)]
        k = s * f
        out = Image.new("RGB", (W, H), "white")
        ix0, iy0 = max(0, x0), max(0, y0)
        ix1, iy1 = min(lv.width, x0 + W / k), min(lv.height, y0 + H / k)
        part = lv.resize((round((ix1 - ix0) * k), round((iy1 - iy0) * k)), Image.LANCZOS, box=(ix0, iy0, ix1, iy1))
        out.paste(part, (round((ix0 - x0) * k), round((iy0 - y0) * k)))
        return out

    r.hold(at(s0), round(0.45 * FPS))                        # first frame: the face
    n = round(1.7 * FPS)
    for i in range(1, n + 1):
        u = i / n
        e = u * u * (3 - 2 * u)                              # ease in and out
        r.frame(at(s0 ** (1 - e) * s1 ** e))
    mine = np.asarray(at(s1)).astype(np.float32)             # V4 at 11.05 s is this same whole-painting frame;
    v4 = v4_frames(11.05, 13.75)                             # fade into its pixels while holding, so the join is clean
    theirs = np.frombuffer(v4[0], np.uint8).reshape(H, W, 3).astype(np.float32)
    m = round(0.25 * FPS)
    for i in range(1, m + 1):
        r.frame(Image.fromarray(np.round(mine + (theirs - mine) * i / m).astype(np.uint8)))
    t_join = r.t()
    for f in v4:
        r.enc.stdin.write(f)
        r.n += 1
    r.sound("canvaslean", 1.0, 0.02, t=t_join + 0.15)        # the studio fills the screen 0.15 s after the join
    r.close()


def eyes_carousel():
    """N5 · Gözler (carousel, one-off): four eyes on the cover (2 x 2, full bleed), then each eye's detail, full bleed."""
    cw, ch = CW // 2, CH // 2
    cov = Image.new("RGB", (CW, CH), "white")
    for i, (s, cx, cy, d, D, _) in enumerate(EYES2):
        img, off, ww = aligned(s, cx, cy, d, D * cw / W, cw, ch)
        cov.paste(img, ((i % 2) * cw, (i // 2) * ch))
    pages = [cov]
    for s, cx, cy, d, D, _ in EYES2:                       # the detail around the eye, as large as the photo allows
        im = load(s)
        wh = im.height * 0.92
        img, off, ww = aligned(s, cx, cy, d, d * CH / wh, CW, CH)
        pages.append(img)
    save_pages("posts/playbook/n5-gozler", pages)
    swipe_preview("posts/playbook/n5-gozler", pages)


def near_far():
    """N4 · Yakından uzağa (carousel): texture, then a face, then the whole painting."""
    pages = [crop_at(src("gxd-is-afk-we-banned-it", "IMG_6743"), 0.47, 0.40, 0.22, CW, CH),
             crop_at(src("gxd-is-afk-we-banned-it", "IMG_6734"), 0.55, 0.55, 0.62, CW, CH),
             fit(src("gxd-is-afk-we-banned-it"), CW, CH)]
    save_pages("posts/playbook/n4-yakindan-uzaga", pages)
    swipe_preview("posts/playbook/n4-yakindan-uzaga", pages)


REDS = [   # chosen by eye from all details: red is the main colour, no signature; (detail, crop position)
    ("details2:q1b3l3-igfluencer/q1b3l3-igfluencer-detail-07.jpg", 0.5),
    ("details:wallsofperception/wallofperception_detail_2.png", 0.2),
    ("details2:cute-but-unemployed-cartoon-figure/cute-but-unemployed-cartoon-figure-detail-08.jpg", 0.2),
    ("details:virgilonvirtualcage/virgilonvirtualcage_detail_5.png", 0.2),
    ("details2:untitled/untitled-detail-01.jpg", 0.2),
    ("details2:when-the-darkness-surrounds-be-among-those-who-burn-the-great-fire/"
     "when-the-darkness-surrounds-be-among-those-who-burn-the-great-fire-detail-10.jpg", 0.5),
]


def colour_family():
    """N7 · Renk ailesi (carousel): six red details from six paintings, 2019-2020 and 2026 mixed; the reddest is the cover."""
    pages = [cover(s, CW, CH, pos) for s, pos in REDS]
    save_pages("posts/playbook/n7-renk-ailesi", pages)
    swipe_preview("posts/playbook/n7-renk-ailesi", pages)


def a5_then_now():
    """A5 · Dün ve bugün (carousel): the 2019 painting, the 2026 painting, two details side by side."""
    old, new = "wings-of-abyss", "articulo-attack-on-mandarin"
    hw = CW // 2
    od = [f for f in M.details_of(old)[1] if min(Image.open(workposts.path_of(f)).size) >= 1300]
    nd = [f for f in M.details_of(new)[1] if min(Image.open(workposts.path_of(f)).size) >= 1300]
    pair = Image.new("RGB", (CW, CH), "white")
    pair.paste(cover(od[0], hw, CH), (0, 0))
    pair.paste(cover(nd[0], CW - hw, CH), (hw, 0))
    pages = [fit(src(old), CW, CH), fit(src(new), CW, CH), pair]
    save_pages("posts/playbook/a5-dun-ve-bugun", pages)
    swipe_preview("posts/playbook/a5-dun-ve-bugun", pages)


EXAMPLES = {"n1": eye_loop, "n2": circle_chain, "n3": real_scale, "n4": near_far, "n5": eyes_carousel, "n7": colour_family, "a5": a5_then_now}

if __name__ == "__main__":
    names = list(EXAMPLES) if sys.argv[1:] == ["all"] else sys.argv[1:]
    for n in names:
        EXAMPLES[n]()
