---
name: watch-reel
description: Use whenever the user shares a TikTok, Instagram reel or X (Twitter) link, or a local video file (mp4/mov/webm), that they want looked at, studied, copied as a reference or broken down. Downloads it without any login and returns a contact sheet of frames, a denser first-3-seconds hook sheet, a timestamped transcript and a metadata JSON (account, caption, date, likes, views, music), all free and local.
---

# watch-reel

Never log in, never use cookies or passwords. yt-dlp fetches public TikTok, Instagram reels and X videos without login. The transcript is made on your own computer by faster-whisper (model `small`, CPU).

## Set up once

1. Install ffmpeg and make sure `ffmpeg` and `ffprobe` run in a terminal.
2. `pip install yt-dlp pillow numpy faster-whisper`
3. Put this folder in `~/.claude/skills/watch-reel/`.

## Run

```
python ~/.claude/skills/watch-reel/watch.py "<url or file>" [--out DIR] [--model small|tiny|base.en|large-v3-turbo] [--frames 24] [--no-transcript]
```

- URL: output goes to `--out` (default `./watch-<url slug>`), with the downloaded `video.mp4` and `video.info.json`.
- Local file: output goes to `<file name>_watch/` next to it (or `--out`).

## Then look (read the images)

1. `hook.jpg`: the first 3 seconds, 12 frames, 0.25 s apart, time-stamped. What the viewer sees in the first 2 seconds.
2. `sheet.jpg`: about 24 frames across the whole clip, time-stamped. Format, pacing, on-screen text, product shown.
3. `transcript.txt` (also `.json`, `.srt`): every spoken line with its time. "(no speech detected)" means music only.
4. `meta.json`: account, caption, date, likes, views and comments (whatever the platform gives), music, length, size.

For a closer look at one moment: `ffmpeg -ss <t> -i video.mp4 -frames:v 1 f.jpg`.

## Notes

- Instagram gives likes and comments but usually no view count. TikTok and X give views.
- Private or removed posts fail with the yt-dlp message. Never work around it with a login.
- If yt-dlp breaks after a platform change: `pip install -U yt-dlp`.
- Describe facts first: what is on screen, what is said, how it is made.
- Study reels to learn how they are built. Make your own pictures, words and sound: do not re-upload someone else's video.
