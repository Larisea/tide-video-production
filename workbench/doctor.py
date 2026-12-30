"""Report actionable full-production prerequisites without downloading data."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
KIT = ROOT / "tools/qwen-tts"
PY = Path(os.environ["TIDE_PYTHON"]) if os.environ.get("TIDE_PYTHON") else (
    KIT / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python"))


def probe(command, cwd=ROOT):
    try:
        result = subprocess.run(command, cwd=cwd, capture_output=True, text=True, timeout=90)
        return result.returncode == 0, (result.stdout.strip() or result.stderr.strip())[-700:]
    except (OSError, subprocess.TimeoutExpired) as exc:
        return False, str(exc)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    checks = {}
    def file(name, path):
        checks[name] = {"ok": path.exists(), "detail": str(path.relative_to(ROOT))}

    for name, path in {
        "production": "studio/produce.py",
        "episode": "pilot/src/episode.tsx",
        "brand": "branding/tide/background-portrait-branded.png",
        "bookend_intro": "studio/templates/tide-bookends/renders/intro-portrait.mp4",
        "bookend_outro": "studio/templates/tide-bookends/renders/outro-portrait.mp4",
        "remotion": "pilot/node_modules/@remotion/cli/remotion-cli.js",
        "three": "studio/templates/tide-bookends/node_modules/three/build/three.module.js",
        "voice": "studio/voice_samples/voice.wav",
        "transcript": "studio/voice_samples/ref_texts.json",
    }.items():
        file(name, ROOT / path)
    checks["node"] = {"ok": bool(shutil.which("node")), "detail": shutil.which("node") or "请安装 Node.js"}
    checks["python"] = {"ok": PY.is_file(), "detail": str(PY)}
    if PY.is_file():
        code = ("import torch, qwen_tts, transformers, numpy, scipy, soundfile, imageio_ffmpeg; "
                "assert torch.cuda.is_available(), 'CUDA 不可用'; "
                "print(torch.cuda.get_device_name(0))")
        ok, detail = probe([str(PY), "-c", code])
        checks["python_cuda"] = {"ok": ok, "detail": detail}
        code = ("import os,sys,pathlib; "
                "os.environ['HF_HOME']=os.environ.get('TIDE_MODEL_HOME',str(pathlib.Path('tools/qwen-tts/模型').resolve())); "
                "sys.path.insert(0,str(pathlib.Path('tools/qwen-tts/程序').resolve())); import core; "
                "core.model_dir(core.TTS_REPO); core.model_dir(core.ASR_REPO); print('模型缓存可读取')")
        ok, detail = probe([str(PY), "-c", code])
        checks["models"] = {"ok": ok, "detail": detail}
    book = ROOT / "studio/templates/tide-bookends"
    ok, detail = probe(["node", "-e",
        "const p=require('playwright');const fs=require('fs');const f=process.env.CHROME_PATH||p.chromium.executablePath();if(!fs.existsSync(f))process.exit(1);console.log(f)"], cwd=book)
    checks["browser"] = {"ok": ok, "detail": detail}
    if args.json:
        print(json.dumps(checks, ensure_ascii=False, indent=2))
    else:
        for name, result in checks.items():
            print(("OK  " if result["ok"] else "FAIL"), name, result["detail"])
    return 0 if all(c["ok"] for c in checks.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
