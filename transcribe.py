#!/usr/bin/env python3
"""Transcribe an audio/video file with faster-whisper (tiny model) and print JSON segments.
Used only for Instagram reels that have no captions. Requires: pip install faster-whisper "av==16.1.0"
(av 19 breaks faster-whisper's audio decode; av 12.3 has no Python 3.14 wheel.)

Speed on free-tier CPUs: the tiny model is pre-downloaded at build time into
./models (see render.yaml), so a reel request never waits on a Hugging Face
download; beam_size=1 keeps decoding as fast as possible."""
import sys, os, json
try:
    from faster_whisper import WhisperModel
except ImportError:
    print(json.dumps({"segments": [], "error": "faster-whisper not installed"}))
    sys.exit(0)

here = os.path.dirname(os.path.abspath(__file__))
models_dir = os.path.join(here, "models")
kwargs = {"device": "cpu", "compute_type": "int8", "cpu_threads": 4}
if os.path.isdir(models_dir):
    kwargs["download_root"] = models_dir
    kwargs["local_files_only"] = True
model = WhisperModel("tiny", **kwargs)
segments, info = model.transcribe(sys.argv[1], vad_filter=True, beam_size=5, condition_on_previous_text=False, repetition_penalty=1.2, no_repeat_ngram_size=3)
out = [{"start": round(s.start, 2), "dur": round(s.end - s.start, 2), "text": s.text.strip()} for s in segments]
print(json.dumps({"language": info.language, "segments": out}))
