"""真克隆旁白路线：用你自己的语音素材（shaguokelong-qwen-tts）合成全片旁白 + 真实字级对齐。

参考音来自 vibe-motion/voice_samples/ 的 U01~U05（N01 为背景噪音，不参与克隆）。
字级时间戳不是按字数估算：用 Whisper-large-v3-turbo 的 cross-attention DTW
逐 token 声学时间戳，经 SequenceMatcher 与稿件字符对齐后生成 words.json，
再由 vm.py words2timeline 产出合规 timeline.json。

用法：
    python studio/scripts/tts_clone.py projects/ai-context-asset
    python studio/scripts/tts_clone.py projects/ai-context-asset --ref 强调重音
    python studio/scripts/tts_clone.py projects/ai-context-asset --ref-by-scene
"""
import argparse
import difflib
import json
import os
import re
import shutil
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
import soundfile as sf
import torch
from scipy.signal import resample_poly

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import vm  # noqa: E402

KIT = Path(os.environ.get("QWEN_TTS_ROOT", ROOT.parent / "tools" / "qwen-tts")).resolve()
os.environ["HF_HOME"] = os.environ.get("TIDE_MODEL_HOME", str(KIT / "模型"))
sys.path.insert(0, str(KIT / "程序"))
os.environ.setdefault("HF_HUB_OFFLINE", "1")
import core  # noqa: E402

# Keep integration output inside this project. Use the installed model cache.
core.SPEED_FILE = ROOT / "speed.json"

SAMPLES = ROOT / "voice_samples"
MANIFEST = SAMPLES / "manifest.json"
REF_CACHE = SAMPLES / "ref_texts.json"
SR = 48000


def get_asr():
    """复用克隆包的 Whisper pipeline，并修复 transformers 5.x 单元素 num_frames 切片问题。"""
    if core._asr is None:
        from transformers import pipeline
        d = core.model_dir(core.ASR_REPO)
        core._asr = pipeline("automatic-speech-recognition", model=str(d), torch_dtype=torch.float16, device="cuda:0")
        orig = core._asr.model._extract_token_timestamps

        def patched(generate_outputs, alignment_heads, time_precision=0.02, num_frames=None, num_input_ids=None):
            if isinstance(num_frames, torch.Tensor) and num_frames.numel() == 1:
                num_frames = int(num_frames.item())
            return orig(generate_outputs, alignment_heads, time_precision=time_precision,
                        num_frames=num_frames, num_input_ids=num_input_ids)

        core._asr.model._extract_token_timestamps = patched
    return core._asr


def to_16k_tmp(pcm: np.ndarray, sr: int, PathCls=Path):
    fd, name = tempfile.mkstemp(suffix=".wav")
    os.close(fd)
    tmp = PathCls(name)
    sf.write(str(tmp), pcm, sr, subtype="PCM_16")
    fd2, name2 = tempfile.mkstemp(suffix=".wav")
    os.close(fd2)
    out = PathCls(name2)
    core.ff(tmp, out, "anull", sr=16000, ch=1)
    tmp.unlink()
    a, _ = sf.read(str(out), dtype="float32")
    out.unlink()
    return a


def ref_text_of(name: str, wav: Path, cache: dict) -> str:
    if name in cache:
        return cache[name]
    txt = core.transcribe(str(wav))
    cache[name] = txt
    REF_CACHE.write_text(json.dumps(cache, ensure_ascii=False, indent=2), encoding="utf-8")
    return txt


def gpt2_byte_decoder():
    """Whisper BPE 的 byte-level 映射（GPT-2 byte encoder 的逆）。"""
    bs = list(range(ord("!"), ord("~") + 1)) + list(range(ord("¡"), ord("¬") + 1)) + list(range(ord("®"), ord("ÿ") + 1))
    cs = bs[:]
    n = 0
    for b in range(256):
        if b not in bs:
            bs.append(b)
            cs.append(256 + n)
            n += 1
    return {chr(c): b for b, c in zip(bs, cs)}


def char_stream(asr, a16: np.ndarray, dur: float):
    """Whisper cross-attention DTW：逐 token 解码并展开为字符级时间流 [(ch, s, e)]。"""
    fe = asr.feature_extractor(a16, sampling_rate=16000, return_tensors="pt", return_attention_mask=True)
    fe = {k: v.to("cuda:0", dtype=torch.float16) for k, v in fe.items()}
    out = asr.model.generate(**fe, language="zh", task="transcribe",
                             return_timestamps=True, return_token_timestamps=True)
    seq = out["sequences"][0].tolist()
    ts = [float(x) for x in out["token_timestamps"][0].tolist()]
    tok = asr.tokenizer
    bd = gpt2_byte_decoder()
    buf, decoded_len, stream = b"", 0, []
    for i, tid in enumerate(seq):
        tk = tok.convert_ids_to_tokens(tid)
        if tk.startswith("<|") and tk.endswith("|>"):
            continue
        s = ts[i]
        e = ts[i + 1] if i + 1 < len(ts) and ts[i + 1] > s else min(dur, s + 0.12)
        if s >= dur:
            continue
        e = min(dur, max(e, s + 0.02))
        try:
            buf += bytes(bd[c] for c in tk)
        except KeyError:
            continue
        text = buf.decode("utf-8", errors="ignore")
        new = text[decoded_len:]
        decoded_len = len(text)
        chars = [c for c in new if not c.isspace()]
        if chars:
            step = (e - s) / len(chars)
            for j, c in enumerate(chars):
                stream.append((c, s + step * j, s + step * (j + 1)))
    return stream


def clean_units(s: str) -> str:
    return "".join(c for c in s if not c.isspace() and c not in "，。！？、,.!?;；:：")


def same_sound(a: str, b: str) -> bool:
    """同音字判定（她/他这类 Whisper 同音误识，声学时间仍然真实）。"""
    na, nb = core.norm(a), core.norm(b)
    if na == nb:
        return True
    if not na or not nb:
        return False
    from pypinyin import lazy_pinyin, Style
    pa = lazy_pinyin(na, style=Style.NORMAL, errors=lambda x: list(x))
    pb = lazy_pinyin(nb, style=Style.NORMAL, errors=lambda x: list(x))
    return pa == pb


def align_to_units(stream, expected_units, min_coverage=0.90):
    """把 Whisper 字符级声学时间流对齐到稿件 unit 序列。匹配率不足直接报错，不做估算。"""
    want_text = clean_units("".join(expected_units))
    got_text = "".join(c for c, _, _ in stream)
    sm = difflib.SequenceMatcher(None, got_text, want_text, autojunk=False)
    pos = {}  # want 索引 -> (s, e)
    matched, homo = 0, 0
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "replace" and (i2 - i1) == (j2 - j1):
            for k in range(j2 - j1):
                if same_sound(got_text[i1 + k], want_text[j1 + k]):
                    _, s, e = stream[i1 + k]
                    pos[j1 + k] = (s, e)
                    matched += 1
                    homo += 1
        elif tag == "equal":
            matched += j2 - j1
            for k in range(j2 - j1):
                _, s, e = stream[i1 + k]
                pos[j1 + k] = (s, e)
    cov = matched / max(1, len(want_text))
    if cov < min_coverage:
        raise RuntimeError(f"声学对齐覆盖率仅 {cov:.1%}（<{min_coverage:.0%}）："
                           f"识别「{got_text[:40]}」≠ 稿件「{want_text[:40]}」")
    # 未匹配字符用相邻锚点线性插值，并计入报告
    anchors = sorted(pos)
    interp = 0
    for j in range(len(want_text)):
        if j in pos:
            continue
        interp += 1
        left = max((a for a in anchors if a < j), default=None)
        right = min((a for a in anchors if a > j), default=None)
        if left is not None and right is not None:
            ls, le = pos[left]
            rs, re_ = pos[right]
            ratio = (j - left) / (right - left)
            s = ls + (rs - ls) * ratio
            e = le + (re_ - le) * ratio
        elif left is not None:
            s, e = pos[left]
            e = s + 0.08
        elif right is not None:
            s, e = pos[right]
            s = max(0.0, e - 0.08)
        else:
            raise RuntimeError("声学对齐没有任何锚点")
        pos[j] = (s, e)
    if interp / max(1, len(want_text)) > 0.12:
        raise RuntimeError(f"声学对齐插值过多：{interp}/{len(want_text)}")
    # 按 unit 边界聚合，并修正单调性
    out, k = [], 0
    for u in expected_units:
        n = len(clean_units(u))
        segs = [pos[k + i] for i in range(n)]
        k += n
        s, e = segs[0][0], segs[-1][1]
        if out and s < out[-1][2] - 0.02:
            s = out[-1][2] - 0.02
        e = max(e, s + 0.02)
        out.append((u, max(0.0, s), e))
    return out, cov, interp, homo


def sound_similarity(want: str, heard: str) -> float:
    """拼音层回译相似度：同音字（再往上/在网上、交给它/交给他）不算念错。"""
    from pypinyin import lazy_pinyin, Style
    f = lambda s: " ".join(lazy_pinyin(core.norm(s), style=Style.NORMAL, errors=lambda x: list(x)))  # noqa: E731
    return difflib.SequenceMatcher(None, f(want), f(heard), autojunk=False).ratio()


def route_ref(name: str, text: str, idx: int, total: int, refs: dict) -> str:
    sys.path.insert(0, str(SAMPLES.parent / "scripts"))
    import voice_samples as vs
    role = vs.route_line(text, idx, total)
    for s in json.loads(MANIFEST.read_text(encoding="utf-8"))["samples"]:
        if s["role"] == role and s["role"] != "room_tone":
            return s["name"]
    return "平稳直叙"


def level_line(a: np.ndarray, target_db=-20.5) -> np.ndarray:
    loud = a[np.abs(a) > 0.01]
    if len(loud) > 100:
        rms = float(np.sqrt(np.mean(loud ** 2)))
        a = a * (10 ** (target_db / 20) / max(rms, 1e-6))
    return np.clip(a, -0.98, 0.98).astype(np.float32)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--ref", default="平稳直叙", help="参考音名（voice_samples/manifest.json 的 name）")
    ap.add_argument("--ref-by-scene", action="store_true", help="按场景路由切换 U01~U05 参考音")
    ap.add_argument("--min-sim", type=float, default=0.85, help="ASR 回译相似度下限")
    ap.add_argument("--keep-old", action="store_true", help="把原旁白备份为 vo/narration_previous.wav")
    a = ap.parse_args()

    p = vm.project_dir(a.project)
    if any((p / f).exists() for f in ("words.json", "clone_report.json", "vo/narration.wav")):
        raise SystemExit("已有配音产物，请先复制项目到新目录再生成。")
    (p / "vo").mkdir(parents=True, exist_ok=True)
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    refs = {s["name"]: ROOT / s["wav"] for s in manifest["samples"] if s["role"] != "room_tone"}
    if a.ref not in refs:
        raise SystemExit(f"参考音「{a.ref}」不存在，可选：{list(refs)}")
    cache = json.loads(REF_CACHE.read_text(encoding="utf-8")) if REF_CACHE.is_file() else {}
    ref_texts = {name: ref_text_of(name, wav, cache) for name, wav in refs.items()}

    asr = get_asr()
    lines = vm.parse_script_lines((p / "script.txt").read_text(encoding="utf-8"))
    old_vo = p / "vo" / "narration.wav"
    if a.keep_old and old_vo.is_file():
        shutil.copy2(old_vo, p / "vo" / "narration_previous.wav")

    pieces, words = [], []
    offset = 0.0
    report = []
    t0 = time.time()
    for idx, ln in enumerate(lines, 1):
        routing_text = ("*" if ln["keywords"] else "") + ln["say"]
        ref_name = route_ref(ln["say"], routing_text, idx - 1, len(lines), refs) if a.ref_by_scene else a.ref
        ref_wav, ref_txt = refs[ref_name], ref_texts[ref_name]
        say = ln["say"]
        try:
            raw, sr = core.synth(say, str(ref_wav), ref_txt)
        except Exception as exc:
            raise SystemExit(f"[clone] 第 {idx} 句合成失败：{exc}")
        # ASR 回译质检：确认克隆没念错字
        tmp = p / "vo" / "_probe.wav"
        sf.write(str(tmp), raw, sr, subtype="PCM_16")
        heard = core.transcribe(str(tmp))
        char_sim = core.similarity(core.say_text(say), heard)
        sim = max(char_sim, sound_similarity(say, heard))
        if sim < a.min_sim:
            tmp.unlink(missing_ok=True)
            raise SystemExit(f"[clone] 第 {idx} 句回译相似度 {sim:.2f}（字形 {char_sim:.2f}）< {a.min_sim}："
                             f"稿件「{say}」/ 听到「{heard}」，请换参考音或重录")

        # 24k -> 48k，逐句响度拉平（不改动字间时间）
        if sr != SR:
            from math import gcd
            g = gcd(SR, sr)
            pcm = resample_poly(raw, SR // g, sr // g).astype(np.float32)
        else:
            pcm = raw.astype(np.float32)
        pcm = level_line(pcm)
        n = min(int(0.008 * SR), len(pcm) // 4)
        if n > 0:
            pcm[:n] *= np.linspace(0, 1, n, dtype=np.float32)
            pcm[-n:] *= np.linspace(1, 0, n, dtype=np.float32)
        dur = len(pcm) / SR
        tmp.unlink(missing_ok=True)

        # 真实字级声学对齐
        a16 = to_16k_tmp(pcm, SR)
        expect = vm.split_units(say)
        stream = char_stream(asr, a16, dur)
        try:
            aligned, cov, interp, homo = align_to_units(stream, expect)
        except RuntimeError as exc:
            raise SystemExit(f"[clone] 第 {idx} 句「{say}」对齐失败：{exc}")
        for unit, s, e in aligned:
            words.append({"word": unit, "start": round(offset + s, 3), "end": round(offset + e, 3)})
        pieces.append(pcm)
        offset += dur
        pause = float(ln["pause"]) if idx < len(lines) else 0.0
        if pause > 0:
            pieces.append(np.zeros(int(round(pause * SR)), dtype=np.float32))
            offset += pause
        report.append({"i": idx, "ref": ref_name, "sim": round(sim, 3), "cov": round(cov, 3),
                       "interp": interp, "homo": homo, "dur": round(dur, 2), "text": say})
        print(f"[clone] {idx:02d}/{len(lines)} ref={ref_name:<5} sim={sim:.2f} cov={cov:.2f} "
              f"interp={interp:<2} homo={homo} +{dur:.2f}s  {say[:26]}", flush=True)

    full = np.concatenate(pieces)
    vo = p / "vo"
    vo.mkdir(parents=True, exist_ok=True)
    sf.write(str(vo / "narration.wav"), full, SR, subtype="PCM_16")
    pub = p / "film" / "public"
    pub.mkdir(parents=True, exist_ok=True)
    sf.write(str(pub / "narration.wav"), full, SR, subtype="PCM_16")
    (p / "words.json").write_text(json.dumps(words, ensure_ascii=False, indent=2), encoding="utf-8")
    (p / "clone_report.json").write_text(json.dumps({
        "ref": a.ref, "ref_by_scene": a.ref_by_scene, "duration": round(len(full) / SR, 3),
        "words": len(words), "elapsed_s": round(time.time() - t0, 1), "lines": report,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[clone] 完成：{len(full)/SR:.2f}s，{len(words)} 个真实对齐字级时间戳，用时 {time.time()-t0:.0f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
