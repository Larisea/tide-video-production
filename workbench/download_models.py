"""Download public model weights to the workbench's local cache."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent
os.environ["HF_HOME"] = os.environ.get("TIDE_MODEL_HOME", str(ROOT / "tools/qwen-tts/模型"))

from huggingface_hub import snapshot_download

for repo in (os.environ.get("TIDE_TTS_MODEL", "Qwen/Qwen3-TTS-12Hz-1.7B-Base"),
             os.environ.get("TIDE_ASR_MODEL", "openai/whisper-large-v3-turbo")):
    print("下载", repo, flush=True)
    snapshot_download(repo_id=repo)
