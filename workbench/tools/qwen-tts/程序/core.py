"""Portable adapter for the official Qwen3-TTS and Transformers APIs."""
import difflib
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import threading

import numpy as np
import soundfile as sf

TTS_REPO = os.environ.get("TIDE_TTS_MODEL", "Qwen/Qwen3-TTS-12Hz-1.7B-Base")
ASR_REPO = os.environ.get("TIDE_ASR_MODEL", "openai/whisper-large-v3-turbo")
GPU = threading.Lock()
_tts = None
_asr = None


def model_dir(repo):
    from huggingface_hub import snapshot_download
    # A snapshot may legitimately omit repository documentation. Check the
    # actual model files before asking the Hub to validate every repo file.
    home = Path(os.environ.get("HF_HOME", Path(__file__).resolve().parents[1] / "模型"))
    cache = Path(os.environ.get("HF_HUB_CACHE", home / "hub"))
    snapshots = cache / ("models--" + repo.replace("/", "--")) / "snapshots"
    if snapshots.is_dir():
        for folder in sorted(snapshots.iterdir(), key=lambda p: p.stat().st_mtime, reverse=True):
            if (folder / "config.json").is_file() and any(
                p.is_file() and p.stat().st_size > 50_000_000
                for p in folder.glob("*.safetensors")
            ):
                return folder
    try:
        return Path(snapshot_download(repo_id=repo, local_files_only=True))
    except Exception as exc:
        raise RuntimeError(f"模型 {repo} 尚未配置，请运行 bootstrap.py --models") from exc


class CloneModel:
    def __init__(self, model):
        self.model = model

    def generate_voice_clone(self, **kwargs):
        # Base cloning uses the supplied reference. The official Base API does
        # not document the CustomVoice 'instruct' parameter.
        kwargs.pop("instruct", None)
        return self.model.generate_voice_clone(**kwargs)


def tts_model():
    global _tts
    if _tts is None:
        import torch
        from qwen_tts import Qwen3TTSModel
        if not torch.cuda.is_available():
            raise RuntimeError("此工作流需要可用的 NVIDIA CUDA PyTorch 环境。")
        dtype = torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16
        _tts = CloneModel(Qwen3TTSModel.from_pretrained(
            str(model_dir(TTS_REPO)), device_map="cuda:0", dtype=dtype,
            attn_implementation="sdpa"))
    return _tts


def to_np(value):
    if hasattr(value, "detach"):
        value = value.detach().float().cpu().numpy()
    return np.asarray(value, dtype=np.float32).squeeze()


def ff(src, dst, af="anull", sr=None, ch=None, extra=()):
    import imageio_ffmpeg
    exe = os.environ.get("FFMPEG_PATH") or shutil.which("ffmpeg") or imageio_ffmpeg.get_ffmpeg_exe()
    cmd = [exe, "-v", "error", "-y", "-i", str(src), "-af", af]
    if sr:
        cmd += ["-ar", str(sr)]
    if ch:
        cmd += ["-ac", str(ch)]
    subprocess.run([*cmd, *extra, str(dst)], check=True)


def norm(text):
    return re.sub(r"[^\w]", "", text or "").lower().replace("〇", "零").replace("两", "二")


def say_text(text):
    return text


def similarity(a, b):
    return difflib.SequenceMatcher(None, norm(a), norm(b), autojunk=False).ratio()


def synth(text, ref_wav, ref_text):
    with GPU:
        wavs, sr = tts_model().generate_voice_clone(
            text=text, language="Chinese", ref_audio=str(ref_wav), ref_text=ref_text)
    return to_np(wavs[0]), int(sr)


def transcribe(path):
    global _asr
    import torch
    from transformers import pipeline
    if _asr is None:
        _asr = pipeline("automatic-speech-recognition", model=str(model_dir(ASR_REPO)),
                        torch_dtype=torch.float16, device="cuda:0")
    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp) / "audio.wav"
        ff(path, wav, sr=16000, ch=1)
        audio, _ = sf.read(wav, dtype="float32")
    result = _asr({"raw": audio, "sampling_rate": 16000},
                  generate_kwargs={"language": "zh", "task": "transcribe"})
    return result["text"].strip()
