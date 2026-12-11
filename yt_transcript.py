#!/usr/bin/env python3
"""YouTube transcript via jdepoix/youtube-transcript-api (MIT).

Usage: yt_transcript.py <video_id> <lang|auto>
Prints one JSON object: {segments, language, captionKind, availableLanguages,
translationLanguages} or {error, code}. Codes: NO_CAPTIONS (video truly has
no usable captions), BLOCKED (YouTube blocked this server IP / bot check),
UNAVAILABLE (private/region/age restricted), ERROR (anything else).
The Node server treats BLOCKED/ERROR as "try the next engine", so a cloud-IP
block here never breaks the site — yt-dlp / TranscriptAPI take over.
"""
import sys, json

def out(obj):
    print(json.dumps(obj, ensure_ascii=False))
    sys.exit(0)

def main():
    video_id = sys.argv[1] if len(sys.argv) > 1 else ""
    want = (sys.argv[2] if len(sys.argv) > 2 else "auto").lower()
    try:
        from youtube_transcript_api import YouTubeTranscriptApi
        from youtube_transcript_api._errors import (
            TranscriptsDisabled, NoTranscriptFound, VideoUnavailable,
            VideoUnplayable, AgeRestricted, RequestBlocked, IpBlocked,
        )
    except ImportError:
        out({"error": "youtube-transcript-api not installed", "code": "ERROR"})

    api = YouTubeTranscriptApi()
    try:
        tlist = api.list(video_id)
    except (TranscriptsDisabled, NoTranscriptFound):
        out({"error": "This video has no captions/subtitles, so no transcript is available. Try another video.", "code": "NO_CAPTIONS"})
    except (RequestBlocked, IpBlocked):
        out({"error": "YouTube blocked this server IP for the fast engine.", "code": "BLOCKED"})
    except (VideoUnavailable, VideoUnplayable, AgeRestricted):
        out({"error": "This video is private, age-restricted or not available in the server's country.", "code": "UNAVAILABLE"})
    except Exception as e:  # network etc. — let the next engine try
        out({"error": str(e)[:200], "code": "ERROR"})

    transcripts = list(tlist)
    if not transcripts:
        out({"error": "This video has no captions/subtitles, so no transcript is available. Try another video.", "code": "NO_CAPTIONS"})

    available = [{
        "code": t.language_code,
        "name": t.language,
        "kind": "asr" if t.is_generated else "manual",
        "translatable": bool(t.is_translatable),
    } for t in transcripts]

    def pick(lang):
        # manual captions in that language first, then auto-generated
        for gen in (False, True):
            for t in transcripts:
                if t.is_generated == gen and (t.language_code == lang or t.language_code.startswith(lang + "-")):
                    return t
        return None

    chosen, translated_from = None, None
    if want and want != "auto":
        chosen = pick(want)
        if chosen is None:
            # No native track in the wanted language: use YouTube's own
            # auto-translation of a translatable track (jdepoix feature).
            base = pick("en") or pick("hi") or next((t for t in transcripts if t.is_translatable), None)
            if base is not None and base.is_translatable:
                try:
                    chosen = base.translate(want)
                    translated_from = base.language_code
                except Exception:
                    chosen = None
    if chosen is None:
        chosen = pick("en") or pick("hi") or \
            next((t for t in transcripts if not t.is_generated), None) or transcripts[0]

    try:
        fetched = chosen.fetch()
    except (RequestBlocked, IpBlocked):
        out({"error": "YouTube blocked this server IP for the fast engine.", "code": "BLOCKED"})
    except Exception as e:
        out({"error": str(e)[:200], "code": "ERROR"})

    segments = [{
        "start": round(float(s.start), 3),
        "dur": round(float(s.duration), 3),
        "text": " ".join(str(s.text).split()),
    } for s in fetched if str(s.text).strip()]
    if not segments:
        out({"error": "Captions were found but they are empty.", "code": "NO_CAPTIONS"})

    out({
        "segments": segments,
        "language": fetched.language_code,
        "languageName": fetched.language,
        "captionKind": "auto-generated" if fetched.is_generated else "manual",
        "translatedFrom": translated_from,
        "availableLanguages": available,
        "translationLanguages": [
            {"code": l.language_code, "name": l.language}
            for l in (chosen.translation_languages or [])
        ][:40] if getattr(chosen, "is_translatable", False) else [],
    })

if __name__ == "__main__":
    main()
