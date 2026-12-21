# watch-reel

A Claude Code skill that takes any reel apart so Claude can study it with you.

Paste a TikTok, Instagram reel or X video link (or a local video file) and you get:

| File | What it is |
|---|---|
| `hook.jpg` | The first 3 seconds, 12 frames, 0.25 s apart, each with its time. What a viewer sees before deciding to stay. |
| `sheet.jpg` | 24 frames across the whole video, each with its time. The format, the pacing, the on-screen text. |
| `transcript.txt` | Every spoken line with its time (also `.srt` and `.json`). |
| `meta.json` | Account, caption, date, likes, comments and views (whatever the platform gives), music, length. |

Free. It runs on your own computer. No login, no cookies, no paid API.

## Install

1. Install [ffmpeg](https://ffmpeg.org/download.html) so that `ffmpeg` and `ffprobe` run in a terminal.
2. `pip install yt-dlp pillow numpy faster-whisper`
3. Put this folder in your Claude skills folder:

```
git clone https://github.com/ossijan/watch-reel ~/.claude/skills/watch-reel
```

Or tell Claude Code: "Install the skill from https://github.com/ossijan/watch-reel into my user skills folder."

## Use

In Claude Code, paste a link and say what you want:

```
Watch this reel and tell me why it works: https://www.instagram.com/reel/...
```

Or run it yourself:

```
python ~/.claude/skills/watch-reel/watch.py "<url or file>" [--out DIR] [--frames 24] [--model small] [--no-transcript]
```

## The three prompts I use after it

1. `Watch this reel: <link>`
2. `Write down how it is built: the hook, every beat with its time, what is on screen, how the captions move, where the ask comes.`
3. `Now write my reel on that same structure, about <my product>, with my own words and my own pictures.`

Study how a reel is built. Make your own pictures, words and sound: do not re-upload someone else's video.

## Notes

- Instagram gives likes and comments but usually no view count. TikTok and X give views.
- Private or removed posts fail with the yt-dlp message. Never work around that with a login.
- If a platform changes and the download breaks: `pip install -U yt-dlp`.
- The transcript is made by faster-whisper (model `small`) on your CPU. If faster-whisper lives in another Python, set `WATCH_REEL_PYTHON` to that Python.

MIT licence.
