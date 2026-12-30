"""Install the local workbench. Model downloads are opt-in."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import venv

ROOT = Path(__file__).resolve().parent
KIT = ROOT / "tools/qwen-tts"
PY = KIT / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def run(*args, cwd=ROOT, env=None):
    print("+", subprocess.list2cmdline([str(a) for a in args]), flush=True)
    subprocess.run([str(a) for a in args], cwd=cwd, env=env, check=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--models", action="store_true", help="下载语音和对齐模型")
    parser.add_argument("--torch-index-url", help="与显卡驱动匹配的 PyTorch 官方 CUDA wheel 索引")
    args = parser.parse_args()
    if sys.version_info[:2] != (3, 12):
        parser.error("请使用 Python 3.12 创建环境")
    from unpack_assets import unpack
    unpack()
    npm = shutil.which("npm")
    if not shutil.which("node") or not npm:
        parser.error("请先安装 Node.js 和 npm，并加入 PATH")
    if not PY.is_file():
        venv.EnvBuilder(with_pip=True).create(KIT / ".venv")
    run(PY, "-m", "pip", "install", "--upgrade", "pip")
    if args.torch_index_url:
        run(PY, "-m", "pip", "install", "torch", "torchaudio", "--index-url", args.torch_index_url)
    run(PY, "-m", "pip", "install", "-r", ROOT / "requirements.txt")
    run(npm, "ci", cwd=ROOT / "pilot")
    book = ROOT / "studio/templates/tide-bookends"
    run(npm, "ci", cwd=book)
    run(npm, "install", "--no-save", "--package-lock=false", "playwright@1.56.1", cwd=book)
    run("node", book / "node_modules/playwright/cli.js", "install", "chromium", cwd=book)
    if args.models:
        run(PY, ROOT / "download_models.py")
    print("安装结束。请配置授权参考音，再运行 doctor.py。")


if __name__ == "__main__":
    main()
