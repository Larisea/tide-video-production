"""Inspect the local production workspace without changing files."""
import argparse
import json
from pathlib import Path

def inspect(root):
    checks = {
        "production_entry": "studio/produce.py",
        "remotion_project": "pilot/package.json",
        "hyperframes_project": "studio/hyperframes-lab/package.json",
        "local_tts": "tools/qwen-tts/.venv/Scripts/python.exe",
        "brand_template": "branding/tide/covers/README.md",
    }
    return {name: {"present": (root / path).exists(), "path": path}
            for name, path in checks.items()}

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path.cwd())
    args = parser.parse_args()
    result = inspect(args.root.resolve())
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["production_entry"]["present"] else 1

if __name__ == "__main__":
    raise SystemExit(main())
