#!/usr/bin/env python
"""watch.py - turn a TikTok / Instagram reel / X video URL, or a local video file, into things Claude can look at.

Usage:  python watch.py <url-or-file> [--out DIR] [--model small] [--frames 24] [--no-transcript]
Output (in DIR, default: next to the file, or ./watch-<id> for URLs):
  video.mp4 (URL only) / meta.json / sheet.jpg (frames across the whole clip, time-stamped)
  hook.jpg (first 3 s, 0.25 s apart) / transcript.txt / transcript.json / transcript.srt
No login, no cookies, no paid API. Needs: ffmpeg on PATH, and  pip install yt-dlp pillow numpy faster-whisper
(faster-whisper runs on the CPU, int8). If faster-whisper lives in another Python, set WATCH_REEL_PYTHON to it.
"""
import argparse, json, os, re, subprocess, sys, shutil, tempfile
from pathlib import Path

WHISPER_PY = Path(os.environ.get("WATCH_REEL_PYTHON") or sys.executable)


def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", **kw)


def probe(path):
    r = run(["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(path)])
    j = json.loads(r.stdout or "{}")
    v = next((s for s in j.get("streams", []) if s.get("codec_type") == "video"), {})
    a = next((s for s in j.get("streams", []) if s.get("codec_type") == "audio"), None)
    return {
        "duration_s": round(float(j.get("format", {}).get("duration", 0) or 0), 2),
        "width": v.get("width"), "height": v.get("height"),
        "fps": v.get("avg_frame_rate"), "has_audio": a is not None,
        "size_mb": round(int(j.get("format", {}).get("size", 0) or 0) / 1e6, 2),
    }


def download(url, out):
    out.mkdir(parents=True, exist_ok=True)
    cmd = [sys.executable, "-m", "yt_dlp", "--no-playlist", "--no-progress", "--write-info-json",
           "-f", "bv*+ba/b", "--merge-output-format", "mp4", "-o", str(out / "video.%(ext)s"), url]
    r = run(cmd)
    if r.returncode != 0 or not (out / "video.mp4").exists():
        sys.exit("DOWNLOAD FAILED (no login is ever used):\n" + (r.stderr or r.stdout)[-1500:])
    info = {}
    ij = out / "video.info.json"
    if ij.exists():
        info = json.loads(ij.read_text(encoding="utf-8"))
    return out / "video.mp4", info


def meta_from_info(info, url):
    keep = ["extractor", "id", "uploader", "uploader_id", "channel", "title", "description", "upload_date",
            "timestamp", "like_count", "view_count", "comment_count", "repost_count", "duration",
            "track", "artist", "album", "webpage_url", "tags"]
    m = {k: info.get(k) for k in keep if info.get(k) is not None}
    m["caption"] = info.get("description") or info.get("title")
    m["source_url"] = url
    return m


def extract(video, secs_list, tmp, prefix):
    from PIL import Image
    imgs = []
    for i, t in enumerate(secs_list):
        f = tmp / f"{prefix}{i:03d}.jpg"
        run(["ffmpeg", "-y", "-v", "error", "-ss", f"{t:.3f}", "-i", str(video), "-frames:v", "1",
             "-vf", "scale=-2:480", "-q:v", "3", str(f)])
        if f.exists():
            imgs.append((t, Image.open(f).convert("RGB")))
    return imgs


def sheet(imgs, path, cols, label=True, cell_h=360):
    from PIL import Image, ImageDraw
    if not imgs:
        return
    cells = []
    for t, im in imgs:
        w = int(im.width * cell_h / im.height)
        im = im.resize((w, cell_h))
        if label:
            d = ImageDraw.Draw(im)
            txt = f"{t:.2f}s"
            d.rectangle([0, 0, 8 * len(txt) + 10, 20], fill=(0, 0, 0))
            d.text((5, 4), txt, fill=(255, 255, 0))
        cells.append(im)
    cw = max(c.width for c in cells)
    rows = (len(cells) + cols - 1) // cols
    S = Image.new("RGB", (cw * cols, cell_h * rows), (20, 20, 20))
    for i, c in enumerate(cells):
        S.paste(c, ((i % cols) * cw, (i // cols) * cell_h))
    S.save(path, quality=82)


def srt_time(t):
    h, rem = divmod(t, 3600); m, s = divmod(rem, 60)
    return f"{int(h):02d}:{int(m):02d}:{int(s):02d},{int((s % 1) * 1000):03d}"


def transcribe(video, out, model):
    """Runs faster-whisper in its own process (WATCH_REEL_PYTHON, or this Python)."""
    py = str(WHISPER_PY) if WHISPER_PY.exists() else sys.executable
    code = r'''
import sys, json, subprocess
import numpy as np
from faster_whisper import WhisperModel
video, model = sys.argv[1], sys.argv[2]
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", video, "-vn", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], capture_output=True).stdout
audio = np.frombuffer(raw, dtype=np.float32)
m = WhisperModel(model, device="cpu", compute_type="int8")
segs, info = m.transcribe(audio, vad_filter=True, word_timestamps=False)
out = [{"start": round(s.start, 2), "end": round(s.end, 2), "text": s.text.strip()} for s in segs]
print(json.dumps({"language": info.language, "probability": round(info.language_probability, 2), "segments": out}))
'''
    r = run([py, "-c", code, str(video), model])
    try:
        data = json.loads(r.stdout.strip().splitlines()[-1])
    except Exception:
        (out / "transcript.txt").write_text("[transcription failed]\n" + (r.stderr or "")[-800:], encoding="utf-8")
        return None
    segs = data["segments"]
    (out / "transcript.json").write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
    (out / "transcript.srt").write_text("\n".join(
        f"{i+1}\n{srt_time(s['start'])} --> {srt_time(s['end'])}\n{s['text']}\n" for i, s in enumerate(segs)), encoding="utf-8")
    (out / "transcript.txt").write_text(
        f"language: {data['language']} ({data['probability']})\n" +
        ("\n".join(f"[{s['start']:.1f}-{s['end']:.1f}] {s['text']}" for s in segs) if segs else "(no speech detected)") + "\n",
        encoding="utf-8")
    return data


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("--out")
    ap.add_argument("--model", default="small")
    ap.add_argument("--frames", type=int, default=24)
    ap.add_argument("--no-transcript", action="store_true")
    a = ap.parse_args()

    info = {}
    if re.match(r"^https?://", a.src):
        out = Path(a.out) if a.out else Path.cwd() / ("watch-" + re.sub(r"\W+", "_", a.src.split("//", 1)[1])[:60])
        video, info = download(a.src, out)
        meta = meta_from_info(info, a.src)
    else:
        video = Path(a.src).resolve()
        if not video.exists():
            sys.exit(f"not found: {video}")
        out = Path(a.out) if a.out else video.with_suffix("").parent / (video.stem + "_watch")
        out.mkdir(parents=True, exist_ok=True)
        meta = {"source_file": str(video)}
        sib = video.with_suffix(".info.json")
        if sib.exists():
            meta.update(meta_from_info(json.loads(sib.read_text(encoding="utf-8")), None))
    meta["video"] = probe(video)
    dur = meta["video"]["duration_s"] or 1.0

    tmp = Path(tempfile.mkdtemp(prefix="watch-"))
    try:
        n = max(6, min(a.frames, int(dur * 2)))
        times = [dur * (i + 0.5) / n for i in range(n)]
        sheet(extract(video, times, tmp, "s"), out / "sheet.jpg", cols=6 if n > 12 else 4)
        hook_t = [min(i * 0.25, max(dur - 0.05, 0)) for i in range(12)]
        sheet(extract(video, hook_t, tmp, "h"), out / "hook.jpg", cols=6, cell_h=300)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    tr = None
    if not a.no_transcript and meta["video"]["has_audio"]:
        tr = transcribe(video, out, a.model)
    meta["transcript_language"] = tr["language"] if tr else None
    (out / "meta.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"OUT {out}")
    print(f"Look at: {out/'sheet.jpg'}  {out/'hook.jpg'}  read: {out/'transcript.txt'}  {out/'meta.json'}")


if __name__ == "__main__":
    main()
