# /// script
# requires-python = ">=3.11"
# dependencies = ["pyobjc-framework-Vision", "pyobjc-framework-Quartz"]
# ///
"""Turn the raw live screen recording into narrated clips for the Remotion `Final` composition.

For each segment in segments.json:
  1. narrate it with Kokoro af_heart (the local-tts setup) -> public/audio/<id>.wav;
  2. cut its ranges out of the raw recording and speed them up so the clip lasts as long as the
     narration (never slowed down; a short clip holds its last frame instead);
  3. blur every place where the presenter's name is on screen (found with macOS Vision OCR), and
     the signed-in GitHub avatar;
  4. write src/data/live.json with the clip, audio, captions and the speed shown on screen.

Run from the repository root:  uv run video/live/build_live.py
"""
import json
import re
import subprocess
from pathlib import Path

import Quartz
import Vision
from Foundation import NSURL

ROOT = Path(__file__).resolve().parents[2]
VIDEO = ROOT / "video"
SPEAK = Path("/Users/alperkaratas/Codes/Alper/ClaudeTests/tts")
LEAD, PAD, FPS = 0.3, 0.7, 30
MAX_SPEED = 3.0
NAME = re.compile(r"Alper", re.I)          # the presenter's name in Jira and Rovo
MANUAL_BLUR = {"live8": [(1846, 40, 74, 64)]}  # GitHub avatar (x, y, w, h) in the raw frame


def run(cmd, **kw):
    return subprocess.run(cmd, check=True, capture_output=True, text=True, **kw)


def duration(path):
    out = run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)])
    return float(out.stdout)


def narrate(seg):
    wav = VIDEO / "public" / "audio" / f"{seg['id']}.wav"
    txt = VIDEO / "live" / "narration" / f"{seg['id']}.txt"
    txt.parent.mkdir(exist_ok=True)
    txt.write_text(seg["narration"] + "\n")
    if not wav.exists() or wav.stat().st_mtime < txt.stat().st_mtime:
        run([str(SPEAK / ".venv/bin/python"), "speak.py", "--file", str(txt), "--out", str(wav)], cwd=SPEAK)
    return wav, duration(wav)


def ocr_boxes(raw, t):
    """Boxes (x, y, w, h) in pixels where the presenter's name is visible at time t."""
    png = Path("/tmp") / "bugorigin_ocr.png"
    run(["ffmpeg", "-loglevel", "error", "-y", "-ss", str(t), "-i", str(raw), "-frames:v", "1", str(png)])
    url = NSURL.fileURLWithPath_(str(png))
    src = Quartz.CGImageSourceCreateWithURL(url, None)
    img = Quartz.CGImageSourceCreateImageAtIndex(src, 0, None)
    w, h = Quartz.CGImageGetWidth(img), Quartz.CGImageGetHeight(img)
    req = Vision.VNRecognizeTextRequest.alloc().init()
    req.setRecognitionLevel_(Vision.VNRequestTextRecognitionLevelAccurate)
    handler = Vision.VNImageRequestHandler.alloc().initWithCGImage_options_(img, None)
    handler.performRequests_error_([req], None)
    boxes = []
    for obs in req.results() or []:
        text = obs.topCandidates_(1)[0].string()
        if NAME.search(text):
            b = obs.boundingBox()  # normalised, origin bottom-left
            x, y = b.origin.x * w, (1 - b.origin.y - b.size.height) * h
            boxes.append((int(x) - 8, int(y) - 6, int(b.size.width * w) + 16, int(b.size.height * h) + 12))
    return boxes


def blur_windows(raw, seg):
    """[(x, y, w, h, t0, t1)] in raw time; OCR every half second, each hit blurred for +-1 s."""
    wins = []
    for a, b in seg["ranges"]:
        t = a
        while t <= b:
            for box in ocr_boxes(raw, t):
                wins.append((*box, max(a, t - 1.0), min(b, t + 1.0)))
            t += 0.5
        for box in MANUAL_BLUR.get(seg["id"], []):
            wins.append((*box, a, b))
    # Merge hits of the same place in consecutive seconds into one window.
    merged = []
    for w in sorted(wins, key=lambda w: (w[0] // 20, w[1] // 20, w[4])):
        m = merged[-1] if merged else None
        if m and abs(m[0] - w[0]) < 20 and abs(m[1] - w[1]) < 20 and w[4] <= m[5]:
            merged[-1] = (min(m[0], w[0]), min(m[1], w[1]), max(m[2], w[2]), max(m[3], w[3]), m[4], max(m[5], w[5]))
        else:
            merged.append(w)
    return merged


def cut(raw, seg, target):
    out = VIDEO / "public" / "live" / f"{seg['id']}.mp4"
    out.parent.mkdir(exist_ok=True)
    raw_len = sum(b - a for a, b in seg["ranges"])
    speed = max(1.0, raw_len / target)
    if not seg.get("timelapse"):
        speed = min(speed, MAX_SPEED)  # keep real interactions readable; silence fills the rest
    hold = max(0.0, target - raw_len / speed)
    wins = blur_windows(raw, seg)
    chains, labels = [], []
    for i, (a, b) in enumerate(seg["ranges"]):
        chain = f"[in{i}]trim={a}:{b},format=yuv420p"
        chains.append(chain + f"[r{i}]")
        cur = f"r{i}"
        for j, (x, y, w, h, t0, t1) in enumerate(w for w in wins if a <= w[4] < b):
            x, y = max(0, x), max(0, y)
            chains.append(f"[{cur}]split[m{i}_{j}][s{i}_{j}];[s{i}_{j}]crop={w}:{h}:{x}:{y},gblur=sigma=14[b{i}_{j}];"
                          f"[m{i}_{j}][b{i}_{j}]overlay={x}:{y}:enable='between(t,{t0},{t1})'[o{i}_{j}]")
            cur = f"o{i}_{j}"
        chains.append(f"[{cur}]setpts=(PTS-STARTPTS)/{speed:.4f}[p{i}]")
        labels.append(f"[p{i}]")
    n = len(labels)
    chains.insert(0, f"[0:v]split={n}" + "".join(f"[in{i}]" for i in range(n)) if n > 1 else "[0:v]null[in0]")
    chains.append("".join(labels) + f"concat=n={n}:v=1:a=0,fps={FPS},tpad=stop_mode=clone:stop_duration={hold:.2f}[v]")
    run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(raw), "-filter_complex", ";".join(chains),
         "-map", "[v]", "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", str(out)])
    return out, speed, len(wins), raw_len / speed + hold


def sentences(text):
    return [s.strip() for s in re.split(r"(?<=[.:?!])\s+", text) if s.strip()]


def main():
    spec = json.loads((VIDEO / "live" / "segments.json").read_text())
    raw = ROOT / spec["source"]
    data = []
    for seg in spec["segments"]:
        wav, secs = narrate(seg)
        target = secs + LEAD + PAD
        clip, speed, blurred, length = cut(raw, seg, target)
        data.append({"id": seg["id"], "clip": f"live/{clip.name}", "audio": f"audio/{wav.name}",
                     "seconds": round(secs, 2), "frames": round(length * FPS), "speed": round(speed, 1),
                     "timelapse": bool(seg.get("timelapse")), "captions": sentences(seg["narration"])})
        print(f"{seg['id']}: narration {secs:.1f}s, speed x{speed:.1f}, blur windows {blurred}")
    (VIDEO / "src" / "data" / "live.json").write_text(json.dumps(data, indent=1) + "\n")
    total = sum(d["frames"] for d in data) / FPS
    print(f"live section: {total:.1f}s")


if __name__ == "__main__":
    main()
