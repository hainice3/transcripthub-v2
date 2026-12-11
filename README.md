# TranscriptHub v2 — YouTube & Instagram Reel Transcript Generator

Free, advanced, smooth transcript website. Paste a YouTube video / Shorts /
public Instagram Reel link and get the full transcript with clickable
timestamps, AI summary, auto chapters, keywords, translation, search,
bulk mode, history, dark/light theme and TXT / SRT / VTT / JSON / PDF downloads.

## How it stays smooth: multi-engine fallback

**YouTube** (first engine that succeeds wins; results are cached):

1. **[jdepoix/youtube-transcript-api](https://github.com/jdepoix/youtube-transcript-api)**
   (MIT, `yt_transcript.py`) — fastest, free, no API key. Lists every caption
   track, prefers manual over auto-generated, and uses YouTube's own
   auto-translation when the requested language has no native track.
   Weakness: YouTube blocks many cloud IPs (`RequestBlocked`/`IpBlocked`) —
   that failure is expected and simply hands over to engine 2.
2. **yt-dlp** json3 captions — if the requested language track is
   rate-limited (HTTP 429), it falls back to another language track instead
   of failing the request.
3. **TranscriptAPI** (optional, `TRANSCRIPT_API_KEY` env var, 1 credit) —
   only when both free engines fail, so credits are spent solely on videos
   the free routes cannot read. Never called when both free engines agree
   the video has no captions.
4. **Watch-page scrape** — last resort.

**Instagram Reels** (public only): yt-dlp captions first; if the reel has no
captions, **Whisper AI** (`faster-whisper` tiny, `transcribe.py`) transcribes
the audio. No system ffmpeg needed — audio is downloaded as-is and decoded
via PyAV.

## Run locally

```bash
python3 -m venv .venv
.venv/bin/pip install yt-dlp youtube-transcript-api faster-whisper "av==12.3.0"
node server.js          # http://localhost:3000  (PORT env to change)
```

Zero npm dependencies (Node >= 18). Optional: set `TRANSCRIPT_API_KEY` to
enable engine 3.

## Deploy (Render free tier)

`render.yaml` is included: Node web service, build installs the Python
engines into `.venv`, start `node server.js`. Set `TRANSCRIPT_API_KEY` in
the Render dashboard (never commit it). Note: free tier sleeps when idle
(first request can take ~50s to wake) and Whisper on a captionless reel
takes roughly the reel's length to process.

## API

- `POST /api/transcript` `{ "url": "...", "lang": "auto|en|hi|..." }` →
  `{ platform, engine, title, author, thumbnail, duration, language,
     captionKind, availableLanguages, segments[{start,dur,text}], tookMs,
     analysis{summary, chapters, keywords, wordCount, readingMinutes} }`
- `POST /api/translate` `{ "text": "...", "target": "hi" }`
- `GET /health` → engine list + whether the credit fallback is configured

Transcripts belong to the original creators; use them fairly.
