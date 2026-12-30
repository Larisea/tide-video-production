"""Install a user-authorized reference recording locally."""
import argparse
import json
from pathlib import Path
import subprocess

import imageio_ffmpeg
import soundfile as sf

ROOT = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--audio", required=True, type=Path)
    parser.add_argument("--transcript-file", required=True, type=Path,
                        help="UTF-8 文件，内容为参考音逐字稿")
    parser.add_argument("--authorized", action="store_true", help="确认拥有录音使用授权")
    args = parser.parse_args()
    if not args.authorized:
        parser.error("请确认录音使用授权后添加 --authorized")
    transcript = args.transcript_file.read_text(encoding="utf-8-sig").strip()
    if not args.audio.is_file() or not transcript:
        parser.error("需要存在的音频及非空逐字稿")
    folder = ROOT / "studio/voice_samples"
    folder.mkdir(parents=True, exist_ok=True)
    if any(folder.glob("voice.*")) or (folder / "ref_texts.json").exists():
        parser.error("参考音已配置。请先备份并移走 voice_samples 中的旧参考音和配置。")
    temp = folder / "voice-tmp.wav"
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-n",
                    "-i", str(args.audio), "-ac", "1", "-ar", "48000", str(temp)], check=True)
    duration = sf.info(temp).duration
    if duration < 3:
        temp.unlink()
        parser.error("参考音至少需要 3 秒清晰语音")
    temp.rename(folder / "voice.wav")
    (folder / "manifest.json").write_text(json.dumps({"samples": [
        {"name": "平稳直叙", "role": "baseline", "wav": "voice_samples/voice.wav"}
    ]}, ensure_ascii=False, indent=2), encoding="utf-8")
    (folder / "ref_texts.json").write_text(
        json.dumps({"平稳直叙": transcript}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"参考音已保存在本机，时长 {duration:.1f} 秒。")


if __name__ == "__main__":
    main()
