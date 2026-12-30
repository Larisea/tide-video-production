"""Run production commands with the workbench's isolated Python."""
import argparse
from datetime import datetime
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
PY = Path(os.environ["TIDE_PYTHON"]) if os.environ.get("TIDE_PYTHON") else (
    ROOT / "tools/qwen-tts/.venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python"))


def main():
    if not PY.is_file():
        raise SystemExit("请先运行 python bootstrap.py --models")
    args = sys.argv[1:]
    if not args:
        raise SystemExit("用法：python run.py <doctor|new|review|voice|prepare|render|cover|smoke> ...")
    env = {**os.environ, "PYTHONUTF8": "1"}

    def call(*arguments):
        subprocess.run([str(PY), str(ROOT / "studio/produce.py"), *map(str, arguments)],
                       cwd=ROOT, env=env, check=True)

    if args == ["smoke"]:
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        slug = "tide-smoke-" + stamp
        project = ROOT / "projects" / slug
        project.parent.mkdir(exist_ok=True)
        call("new", project)
        (project / "script.txt").write_text(
            "[声音]\n先有声音，画面才能跟着节奏走。\n[时间轴]\n字幕的时间来自实际录音。\n", encoding="utf-8")
        (project / "cover.json").write_text(json.dumps({
            "series": "潮序 TIDE", "titleA": "声音如何", "titleB": "带动画面",
            "deck": "从录音到字幕时间轴", "theme": "white", "issue": "DEMO", "art": ""
        }, ensure_ascii=False), encoding="utf-8")
        (project / "visuals.json").write_text(json.dumps({
            "声音": {"title": "声音决定节奏", "nodes": ["口播稿", "语音合成", "音频"]},
            "时间轴": {"title": "字幕跟随录音", "nodes": ["录音", "时间戳", "字幕"]}
        }, ensure_ascii=False), encoding="utf-8")
        call("review", project)
        call("voice", project)
        call("prepare", project, slug)
        call("render", slug, "--test")
        print("样片", ROOT / "studio/renders" / (slug + ".mp4"))
    else:
        call(*args)


if __name__ == "__main__":
    main()
