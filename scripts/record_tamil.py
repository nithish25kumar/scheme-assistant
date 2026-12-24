"""Records every Tamil sentence in tamil_lines.py, so that people without a Tamil voice on their phone can hear replies.

    pip install piper-tts==1.9.2        # only for recording, the app itself doesn't need it
    python scripts/record_tamil.py <voice.onnx>

The voice is ta_IN-google-medium from https://huggingface.co/rhasspy/piper-voices, trained on https://openslr.org/65/
(CC BY-SA 4.0). Needs ffmpeg. Clips that exist already are kept, and clips that are no longer used are removed.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from concurrent.futures import ThreadPoolExecutor

from say_tamil import say
from tamil_lines import PACKAGE, lines

OUT = PACKAGE / "static/tamil"
SPEAKER = 4  # the clearest of the 40 when the recordings were turned back into text


def clip_id(sentence: str, speaker: int) -> str:
    """The name covers how the sentence is said too, so a better reading replaces the old clip."""
    return hashlib.sha256(f"{sentence}\n{say(sentence)}\n{speaker}".encode()).hexdigest()[:12]


def main() -> None:
    from piper_tts import PiperVoice, SynthesisConfig
    ap = argparse.ArgumentParser()
    ap.add_argument("voice")
    args = ap.parse_args()
    voice, how = PiperVoice.load(args.voice), SynthesisConfig(speaker_id=SPEAKER, length_scale=1.1)
    OUT.mkdir(exist_ok=True)

    def record(sentence: str) -> tuple[str, str]:
        spoken = say(sentence)
        name = clip_id(sentence, SPEAKER)
        path = OUT / f"{name}.mp3"
        if not path.exists():
            sound = b"".join(c.audio_int16_bytes for c in voice.synthesize(spoken if spoken.endswith("?") else spoken + ".", how))
            subprocess.run(["ffmpeg", "-v", "error", "-f", "s16le", "-ar", str(voice.config.sample_rate), "-ac", "1", "-i", "-",
                            "-af", "loudnorm=I=-18:TP=-2,aresample=22050", "-b:a", "32k", str(path)], input=sound, check=True)
        return sentence, name

    with ThreadPoolExecutor(4) as pool:
        clips = dict(pool.map(record, lines()))
    for old in OUT.glob("*.mp3"):
        if old.stem not in {*clips.values(), "silence"}:
            old.unlink()
    (OUT / "clips.json").write_text(json.dumps(clips, ensure_ascii=False, indent=0), encoding="utf-8")
    print(len(clips), "sentences,", sum(p.stat().st_size for p in OUT.glob("*.mp3")) // 1024, "KB")


if __name__ == "__main__":
    main()
