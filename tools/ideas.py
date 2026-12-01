"""Examples for the playbook's new ideas (N1-N10, A4, A5), with sound effects that tell the cut.

    python3 tools/ideas.py <name> [<name> ...]      # names: see EXAMPLES at the bottom
    python3 tools/ideas.py all

Each example goes to posts/playbook/<folder>/: reel.mp4 (1080 x 1920, 60 fps) and cover.jpg,
or for a carousel 00.jpg, 01.jpg ... plus reel.mp4 as a swipe preview. No music: Yiğit adds it.
The sound is only effects (assets/sfx/, made with ElevenLabs sound generation) placed on each
cut, so the timing can be heard. Whole paintings are never cropped; details fill the frame.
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
    """A carousel as it is swiped: each page shown, then pushed left by the next, with a swipe sound."""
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
            r.sound("swipe", 2.5, 0.02)
            m = round(slide * FPS)
            for k in range(1, m + 1):
                e = 1 - (1 - k / m) ** 3
                r.frame(on_white(p, -round(e * W), pages[i + 1]))
    r.sound("shimmer", 0.35, 0.0)
    r.hold(r.first, 1)
    r.close(cover_img=None)
    pages[0].save(os.path.join(REPO, folder, "cover.jpg"), quality=92)


# ---------- the examples ----------

def src(slug, name=None):
    m, d = M.details_of(slug)
    return m if name is None else M.by_name(d, name)


EYES = [  # (detail, cx, cy, crop width share, painting it belongs to)
    (src("kreatine-klaude-kettlebell", "kreatine-klaude-kettlebell-detail-11"), 0.47, 0.40, 0.24, "kreatine-klaude-kettlebell"),
    (src("gxd-is-afk-we-banned-it", "IMG_6743"), 0.47, 0.38, 0.26, "gxd-is-afk-we-banned-it"),
    (src("kreatine-klaude-kettlebell", "kreatine-klaude-kettlebell-detail-08"), 0.37, 0.60, 0.24, "kreatine-klaude-kettlebell"),
    (src("cellular-spleens", "cellular-spleens-detail-04"), 0.38, 0.50, 0.32, "cellular-spleens"),
    (src("virgil-on-virtual-cage-final-final-finalv9", "virgilonvirtualcage_detail_1"), 0.43, 0.43, 0.36, "virgil-on-virtual-cage-final-final-finalv9"),
    (src("gxd-is-afk-we-banned-it", "IMG_6734"), 0.45, 0.62, 0.26, "gxd-is-afk-we-banned-it"),
    (src("gary-grills-cooper", "garlgrillscooper_detail_2"), 0.50, 0.36, 0.36, "gary-grills-cooper"),
    (src("virgil-on-virtual-cage-final-final-finalv9", "virgilonvirtualcage_detail_3"), 0.50, 0.40, 0.36, "virgil-on-virtual-cage-final-final-finalv9"),
    (src("kreatine-klaude-kettlebell", "kreatine-klaude-kettlebell-detail-01"), 0.45, 0.30, 0.24, "kreatine-klaude-kettlebell"),
    (src("sept-neuf", "IMG_6643"), 0.37, 0.40, 0.24, "sept-neuf"),
]


def n1_eyes():
    """N1 · Göz turu: an eye on every eighth note, then the painting the last eye belongs to."""
    r = Reel("posts/playbook/n1-goz-turu")
    eighth = round(BEAT / 2 * FPS)
    for i, (s, cx, cy, bw, _) in enumerate(EYES):
        r.sound("tick", 1.6, 0.0)
        r.hold(crop_at(s, cx, cy, bw, W, H), eighth * (2 if i == 0 else 1))
    r.sound("impact", 0.9, 0.0)
    r.hold(fit(src(EYES[-1][4])), round(2.2 * FPS))
    r.close()


def features(img):
    a = np.asarray(img.resize((24, 42))).reshape(-1, 3).astype(float) / 255
    mx, mn = a.max(1), a.min(1)
    sat = (mx - mn).mean()
    return np.concatenate([a.mean(0), [sat]])


def n2_colour_chain():
    """N2 · Renk zinciri: each cut lands on the same colour in another painting."""
    works = ["kreatine-klaude-kettlebell", "gxd-is-afk-we-banned-it", "sept-neuf", "angora-mergvs", "cellular-spleens",
             "virgil-on-virtual-cage-final-final-finalv9", "painstaking", "gary-grills-cooper", "walls-of-perception"]
    pool = []
    for w in works:
        for f in M.details_of(w)[1][:8]:
            img = cover(f, W, H)
            pool.append((w, f, img, features(img)))
    start = max(pool, key=lambda p: p[3][0] - p[3][2] + p[3][3])      # the reddest, most saturated
    chain, used = [start], {start[1]}
    while len(chain) < 14:
        last = chain[-1]
        cand = [p for p in pool if p[1] not in used and p[0] != last[0]]
        nxt = min(cand, key=lambda p: np.abs(p[3] - last[3]).sum())
        chain.append(nxt)
        used.add(nxt[1])
    r = Reel("posts/playbook/n2-renk-zinciri")
    eighth = round(BEAT / 2 * FPS)
    for i, p in enumerate(chain):
        r.sound("whoosh", 0.35 if i else 0.0, 0.08)
        r.hold(p[2], eighth * (2 if i == 0 else 1))
    r.sound("shimmer", 0.6, 0.0)
    r.hold(fit(src(chain[-1][0])), round(1.8 * FPS))
    r.close()


def n3_dive():
    """N3 · İçeri dalış: the whole painting first, one accelerating zoom into an eye, back to the whole on the hit."""
    s = src("kreatine-klaude-kettlebell")
    im = load(s)
    ex, ey = 0.465 * im.width, 0.215 * im.height        # the central face
    r = Reel("posts/playbook/n3-iceri-dalis")
    r.hold(view(s, im.width / 2, im.height / 2, im.width), round(0.5 * FPS))
    n = round(3.0 * FPS)
    r.sound("riser", 0.8, 1.9, t=r.t() + 3.0)
    for k in range(1, n + 1):
        e = (k / n) ** 2.6
        vw = im.width * (1 - e) + 420 * e
        cx = im.width / 2 * (1 - e) + ex * e
        cy = im.height / 2 * (1 - e) + ey * e
        r.frame(view(s, cx, cy, vw))
    r.sound("impact", 0.9, 0.0)
    r.hold(view(s, im.width / 2, im.height / 2, im.width), round(1.6 * FPS))
    r.close()


def n4_pulse():
    """N4 · Nabız: the painting still; on every kick a short 3 % push in."""
    s = src("gxd-is-afk-we-banned-it")
    im = load(s)
    base = im.width
    small = im.resize((im.width // 2, im.height // 2), Image.LANCZOS)
    r = Reel("posts/playbook/n4-nabiz")
    beats = 12
    per = BEAT * FPS
    total = round(beats * per)
    for f in range(total):
        tb = (f % per) / FPS                               # seconds since the last kick
        if f % per < 1:
            r.sound("thump", 1.2, 0.0)
        z = 1 + 0.035 * math.exp(-tb / 0.09)
        vw = small.width / z
        fr = Image.new("RGB", (W, H), "white")
        k = W / vw
        pw, ph = round(small.width * k), round(small.height * k)
        x0 = (W - pw) // 2
        y0 = (H - ph) // 2
        cropx = max(0, -x0) / k
        part = small.resize((min(W, pw), min(H, ph)), Image.LANCZOS,
                            box=(cropx, max(0, -y0) / k, small.width - cropx, small.height - max(0, -y0) / k))
        fr.paste(part, (max(0, x0), max(0, y0)))
        r.frame(fr)
    r.close()


def split_pair(top_src, bottom_src, folder):
    """N5 · Yan yana (and A5 as a reel): two paintings on the two halves, swapping on the beat."""
    hh = H // 2
    t_det = [f for f in M.details_of(top_src)[1] if min(Image.open(workposts.path_of(f)).size) >= 1300][:6]
    b_det = [f for f in M.details_of(bottom_src)[1] if min(Image.open(workposts.path_of(f)).size) >= 1300][:6]
    r = Reel(folder)
    beat = round(BEAT * FPS)
    ti = bi = 0
    top, bot = cover(t_det[0], W, hh), cover(b_det[0], W, hh)
    for k in range(10):
        if k % 2 == 0:
            ti += 1
            top = cover(t_det[ti % len(t_det)], W, hh)
        else:
            bi += 1
            bot = cover(b_det[bi % len(b_det)], W, hh)
        fr = Image.new("RGB", (W, H), "white")
        fr.paste(top, (0, 0))
        fr.paste(bot, (0, hh))
        r.sound("glitch", 1.0, 0.0)
        r.hold(fr, beat)
    fr = Image.new("RGB", (W, H), "white")
    fr.paste(fit(src(top_src), W, hh - 20), (0, 0))
    fr.paste(fit(src(bottom_src), W, hh - 20), (0, hh + 20))
    r.sound("impact", 0.9, 0.0)
    r.hold(fr, round(2.0 * FPS))
    r.close()


def n5_split():
    split_pair("wings-of-abyss", "articulo-attack-on-mandarin", "posts/playbook/n5-yan-yana")


def n7_near_far():
    """N7 · Yakından uzağa (carousel): texture, then a face, then the whole painting."""
    pages = [crop_at(src("gxd-is-afk-we-banned-it", "IMG_6743"), 0.47, 0.40, 0.22, CW, CH),
             crop_at(src("gxd-is-afk-we-banned-it", "IMG_6734"), 0.55, 0.55, 0.62, CW, CH),
             fit(src("gxd-is-afk-we-banned-it"), CW, CH)]
    save_pages("posts/playbook/n7-yakindan-uzaga", pages)
    swipe_preview("posts/playbook/n7-yakindan-uzaga", pages)


def n8_eyes_grid():
    """N8 · Gözler 3 x 3 (carousel): nine eyes full bleed on the cover, then each eye's painting."""
    cw, ch = CW // 3, CH // 3
    cov = Image.new("RGB", (CW, CH), "white")
    for i, (s, cx, cy, bw, _) in enumerate(EYES[:9]):
        cov.paste(crop_at(s, cx, cy, bw, cw + (1 if i % 3 == 2 else 0), ch), ((i % 3) * cw, (i // 3) * ch))
    seen, pages = [], [cov]
    for _, _, _, _, w in EYES[:9]:
        if w not in seen:
            seen.append(w)
            pages.append(fit(src(w), CW, CH))
    save_pages("posts/playbook/n8-gozler-3x3", pages)
    swipe_preview("posts/playbook/n8-gozler-3x3", pages[:5])


def n10_colour_family():
    """N10 · Renk ailesi (carousel): details in one colour (reds) from different paintings."""
    works = ["kreatine-klaude-kettlebell", "gxd-is-afk-we-banned-it", "sept-neuf", "angora-mergvs", "cellular-spleens",
             "virgil-on-virtual-cage-final-final-finalv9", "painstaking", "baby-rights-101", "cute-but-unemployed-cartoon-figure",
             "the-family-dinner-after-a-night-in-jail"]
    best = []
    for w in works:
        cands = [(f, cover(f, CW, CH)) for f in M.details_of(w)[1][:10]]
        def red(img):
            a = np.asarray(img.resize((40, 50))).astype(float)
            return ((a[..., 0] - a[..., 1:].max(-1)) > 40).mean()
        f, img = max(cands, key=lambda c: red(c[1]))
        best.append((red(img), w, img))
    best.sort(reverse=True)
    slides = [b[2] for b in best[:6]]
    strip = Image.new("RGB", (CW, CH), "white")
    sw = CW // len(slides)
    for i, s in enumerate(slides):
        strip.paste(s.crop(((CW - sw) // 2, 0, (CW - sw) // 2 + sw + (CW % len(slides) if i == len(slides) - 1 else 0), CH)),
                    (i * sw, 0))
    pages = [strip] + slides
    save_pages("posts/playbook/n10-renk-ailesi", pages)
    swipe_preview("posts/playbook/n10-renk-ailesi", pages[:5])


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


EXAMPLES = {"n1": n1_eyes, "n2": n2_colour_chain, "n3": n3_dive, "n4": n4_pulse, "n5": n5_split,
            "n7": n7_near_far, "n8": n8_eyes_grid, "n10": n10_colour_family, "a5": a5_then_now}

if __name__ == "__main__":
    names = list(EXAMPLES) if sys.argv[1:] == ["all"] else sys.argv[1:]
    for n in names:
        EXAMPLES[n]()
