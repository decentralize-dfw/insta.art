"""Short reels from a timeline of segments (playbook: R1 short, M2 3D + painting).

    python3 tools/flash.py <folder>          # renders <folder>/spec.json to <folder>/reel.mp4

spec.json:
  {"fps": 60,
   "segments": [ {"n": 7,   "shot": {"kind": "detail", "src": "..."}},      # full-bleed crop
                 {"n": 132, "shot": {"kind": "fit", "src": "..."}},         # the whole picture fit, never cropped
                 {"n": 180, "video": "path.mp4", "ss": 1.0} ],              # a clip, fit to the width
   "audio": {"src": "posts/montage/virgil-barricade-studio/reel.mp4", "ss": 2.8, "dur": 5.5, "fade": 0.4}}
No audio key: silent (music is added in the app). No end card: the reel loops.
"""
import json, os, subprocess, sys, tempfile

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import montage as M  # noqa: E402

W, H = M.W, M.H
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def fit(src, trim=False):
    im = M.load(src)
    if trim:
        im = M.workposts.trim_margin(im)
    k = min(W / im.width, H / im.height)
    im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    out = Image.new("RGB", (W, H), "white")
    out.paste(im, ((W - im.width) // 2, (H - im.height) // 2))
    return out


def shot(s):
    if s["kind"] == "fit":
        return fit(s["src"], s.get("trim", False))
    return M.detail(s["src"], W, H, s.get("pos"), s.get("box"), s.get("trim", False))


def clip(path, ss, n, fps):
    vf = (f"fps={fps},scale={W}:{H}:force_original_aspect_ratio=decrease:flags=lanczos,"
          f"pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:white,format=rgb24")
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(ss), "-i", os.path.join(REPO, path), "-vf", vf,
                          "-frames:v", str(n), "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    a = np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3)
    return [a[min(i, len(a) - 1)].tobytes() for i in range(n)]


def render(folder):
    spec = json.load(open(os.path.join(folder, "spec.json"), encoding="utf-8"))
    fps = spec.get("fps", 60)
    tmp = tempfile.mkdtemp()
    silent = os.path.join(tmp, "v.mp4")
    enc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                            "-s", f"{W}x{H}", "-r", str(fps), "-i", "-", "-an", "-c:v", "libx264",
                            "-preset", "slow", "-crf", "17", "-pix_fmt", "yuv420p", silent], stdin=subprocess.PIPE)
    total = 0
    for seg in spec["segments"]:
        if "video" in seg:
            for f in clip(seg["video"], seg.get("ss", 0), seg["n"], fps):
                enc.stdin.write(f)
        else:
            data = shot(seg["shot"]).tobytes()
            for _ in range(seg["n"]):
                enc.stdin.write(data)
        total += seg["n"]
    enc.stdin.close()
    if enc.wait():
        sys.exit("ffmpeg failed")
    out = os.path.join(folder, "reel.mp4")
    a = spec.get("audio")
    if a:
        dur = total / fps
        af = f"afade=t=out:st={dur - a.get('fade', 0.3):.3f}:d={a.get('fade', 0.3)},apad"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", silent, "-ss", str(a["ss"]), "-i", os.path.join(REPO, a["src"]),
                        "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-af", af, "-c:a", "aac", "-b:a", "256k",
                        "-t", f"{dur:.4f}", "-movflags", "+faststart", out], check=True)
    else:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", silent, "-c", "copy", "-movflags", "+faststart", out],
                       check=True)
    print(f"{out}  {total / fps:.2f} s")


if __name__ == "__main__":
    render(sys.argv[1])
