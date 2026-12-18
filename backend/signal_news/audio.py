"""Narrate an edition with Kokoro, an open text-to-speech model (Apache 2.0).

Runs inside the GitHub Actions job on CPU: no account, no billing, no daily limit.
Each script segment becomes a chapter, so the web player can jump between stories.

  python -m signal_news.audio daily        narrate the latest daily edition
  python -m signal_news.audio weekly
  python -m signal_news.audio sample       write voice samples to ./voice-samples
"""
import argparse
import os
import subprocess
import tempfile

from .config import Settings
from .store import Store

RATE = 24000
GAP_SECONDS = 0.7
SAMPLE_TEXT = ("Good morning. This is The Signal for Thursday. Three developments stood out today. "
               "First, a major cloud provider cut prices for its AI chips, which could make running models cheaper "
               "for startups and students alike.")


def synthesize(segments: list[str], voice: str, speed: float = 0.95):
    import numpy as np
    from kokoro import KPipeline
    pipeline = KPipeline(lang_code=voice[0], repo_id="hexgrad/Kokoro-82M")
    gap = np.zeros(int(RATE * GAP_SECONDS), dtype=np.float32)
    pieces, starts, cursor = [], [], 0
    for text in segments:
        starts.append(round(cursor / RATE, 1))
        for _, _, audio in pipeline(text, voice=voice, speed=speed):
            chunk = audio.numpy() if hasattr(audio, "numpy") else np.asarray(audio)
            pieces.append(chunk.astype(np.float32))
            cursor += len(chunk)
        pieces.append(gap)
        cursor += len(gap)
    return np.concatenate(pieces), starts, round(cursor / RATE)


def to_mp3(samples) -> bytes:
    import soundfile as sf
    with tempfile.TemporaryDirectory() as tmp:
        wav, mp3 = os.path.join(tmp, "a.wav"), os.path.join(tmp, "a.mp3")
        sf.write(wav, samples, RATE)
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", wav, "-ac", "1", "-b:a", "64k", mp3], check=True)
        with open(mp3, "rb") as f:
            return f.read()


def narrate(kind: str, settings: Settings):
    store = Store(settings)
    edition = store.latest(kind)
    if not edition:
        raise SystemExit("No edition to narrate")
    sections = edition.get("sections") or {}
    script = sections.get("audio_script") or []
    if not script:
        raise SystemExit("This edition has no audio script (the database may need its migration)")
    samples, starts, duration = synthesize([s["text"] for s in script], settings.voice)
    store.ensure_bucket()
    url = store.upload(f"audio/{edition['id']}.mp3", to_mp3(samples), "audio/mpeg")
    stories = {s["id"]: s["headline"] for s in store.stories(edition["story_ids"])}
    def title(i, seg):
        if seg.get("story_id") in stories:
            return stories[seg["story_id"]]
        return "Introduction" if i == 0 else "Close" if i == len(script) - 1 else "Also noticed"
    chapters = [{"start": t, "story_id": seg.get("story_id"), "title": title(i, seg)}
                for i, (t, seg) in enumerate(zip(starts, script))]
    sections["audio"] = {"url": url, "duration": duration, "chapters": chapters, "voice": settings.voice}
    store.call("PATCH", "editions", params={"id": "eq." + edition["id"]}, data={"sections": sections})
    store.prune_audio()
    print(f"Narrated {edition['id']}: {duration // 60} min {duration % 60} s, {len(chapters)} chapters")


def samples(settings: Settings, voices=("af_heart", "af_bella", "bf_emma", "am_michael")):
    os.makedirs("voice-samples", exist_ok=True)
    for v in voices:
        audio, _, _ = synthesize([SAMPLE_TEXT], v)
        with open(f"voice-samples/{v}.mp3", "wb") as f:
            f.write(to_mp3(audio))
        print("Wrote sample", v)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("job", choices=["daily", "weekly", "sample"])
    a = p.parse_args()
    settings = Settings()
    if a.job == "sample":
        samples(settings)
    else:
        narrate(a.job, settings)


if __name__ == "__main__":
    main()
