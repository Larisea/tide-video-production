"""Render a new editable Three.js bookend with synthesized mechanical effects."""
import argparse
from pathlib import Path
import os
import subprocess
import tempfile

import imageio_ffmpeg
import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parent
BOOK = ROOT / "studio/templates/tide-bookends"


def effects(kind):
    rate = 44100
    duration = 6 if kind == "intro" else 8
    audio = np.zeros(rate * duration, dtype=np.float32)
    rng = np.random.default_rng(12)
    clicks = (.72, 1.42, 2.2) if kind == "intro" else (2.35, 3.07, 3.79, 5.1, 5.9)
    for instant in clicks:
        t = np.arange(int(rate * .12)) / rate
        sound = (.035 * rng.normal(size=len(t)) + .07 * np.sin(2*np.pi*760*t)) * np.exp(-70*t)
        start = round(instant * rate)
        audio[start:start+len(t)] += sound
    sweeps = ((.65, .75), (2.95, .65), (4., 1.15)) if kind == "intro" else ((5.05, .9),)
    for instant, length in sweeps:
        t = np.arange(int(rate * length)) / rate
        noise = np.convolve(rng.normal(size=len(t)), np.ones(12)/12, mode="same")
        sound = .035 * noise * np.sin(np.pi*t/length)**2
        start = round(instant * rate)
        audio[start:start+len(t)] += sound
    return audio, rate, duration


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("kind", choices=["intro", "outro"])
    parser.add_argument("layout", choices=["portrait", "landscape"])
    parser.add_argument("--cover", type=Path)
    parser.add_argument("--output", type=Path, required=True, help="必须为新文件")
    args = parser.parse_args()
    output = args.output.resolve()
    if output.exists():
        parser.error("输出文件已存在，请使用新路径")
    output.parent.mkdir(parents=True, exist_ok=True)
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        picture = Path(tmp) / "picture.mp4"
        wav = Path(tmp) / "effects.wav"
        command = ["node", str(BOOK / "render.mjs"), args.kind, args.layout, "--output", str(picture)]
        if args.cover:
            command += ["--cover", str(args.cover.resolve())]
        subprocess.run(command, env={**os.environ, "FFMPEG_PATH": ff}, check=True)
        audio, rate, duration = effects(args.kind)
        sf.write(wav, audio, rate)
        subprocess.run([ff, "-v", "error", "-n", "-i", str(picture), "-i", str(wav),
                        "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac",
                        "-b:a", "160k", "-t", str(duration), "-movflags", "+faststart",
                        str(output)], check=True)
    print(output)


if __name__ == "__main__":
    main()
