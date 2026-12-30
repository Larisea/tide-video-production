"""Synthesize connected passages with one voice reference and align the resulting audio."""
import argparse
import json
import math
import re
import sys
import time
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

import tts_clone as base
import vm


def sentence_text(text):
    text = text.strip()
    return text if text.endswith(("。", "！", "？", "!", "?")) else text + "。"


def passages(lines, limit=62):
    """Keep complete sentences together; never split a word or change script order."""
    groups, current, size = [], [], 0
    for line in lines:
        n = len(vm.split_units(line["say"]))
        if current and size + n > limit:
            groups.append(current)
            current, size = [], 0
        current.append(line)
        size += n
    if current:
        groups.append(current)
    return groups


def resample(a, sr):
    if sr == base.SR:
        return a.astype(np.float32)
    g = math.gcd(sr, base.SR)
    return resample_poly(a, base.SR // g, sr // g).astype(np.float32)


def trim_edges(a, sr):
    """Retain natural breaths, trimming only near-silent padding at passage edges."""
    active = np.flatnonzero(np.abs(a) > 0.008)
    if not len(active):
        raise ValueError("合成结果为空")
    left = max(0, int(active[0]) - int(.055 * sr))
    right = min(len(a), int(active[-1]) + int(.12 * sr))
    return a[left:right].copy(), left


def soft_join(previous, current, sr, pause=.16):
    """Join only quiet edges, retaining a short breath instead of overlapping speech."""
    n = min(int(.018 * sr), len(previous), len(current))
    if n:
        previous = previous.copy()
        current = current.copy()
        previous[-n:] *= np.linspace(1, 0, n, dtype=np.float32)
        current[:n] *= np.linspace(0, 1, n, dtype=np.float32)
    gap = np.zeros(round(pause * sr), dtype=np.float32)
    return np.concatenate((previous, gap, current)), (len(previous) + len(gap)) / sr


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("project")
    parser.add_argument("--ref", default="平稳直叙")
    parser.add_argument("--max-units", type=int, default=96)
    parser.add_argument("--attempts", type=int, default=3)
    args = parser.parse_args()
    if not 20 <= args.max_units <= 120 or not 1 <= args.attempts <= 5:
        raise SystemExit("每段长度应为 20–120，尝试次数应为 1–5")
    project = vm.project_dir(args.project)
    if any((project / p).exists() for p in ("words.json", "clone_report.json", "vo/narration.wav")):
        raise SystemExit("已有配音产物，请复制稿件到新目录。")
    manifest = json.loads(base.MANIFEST.read_text(encoding="utf-8"))
    refs = {s["name"]: base.ROOT / s["wav"] for s in manifest["samples"] if s["role"] != "room_tone"}
    if args.ref not in refs:
        raise SystemExit(f"找不到参考音 {args.ref}")
    cache = json.loads(base.REF_CACHE.read_text(encoding="utf-8")) if base.REF_CACHE.exists() else {}
    ref_text = base.ref_text_of(args.ref, refs[args.ref], cache)
    lines = vm.parse_script_lines((project / "script.txt").read_text(encoding="utf-8-sig"))
    groups = passages(lines, args.max_units)
    asr = base.get_asr()
    (project / "vo").mkdir(exist_ok=True)
    words, report, audio = [], [], None
    offset, started = 0.0, time.time()
    pending, i = list(groups), 0
    while pending:
        group = pending.pop(0)
        i += 1
        text = "".join(sentence_text(line["say"]) for line in group)
        expected = [u for line in group for u in vm.split_units(line["say"])]
        error = None
        for attempt in range(args.attempts):
            try:
                raw, sr = base.core.synth(text, str(refs[args.ref]), ref_text)
                pcm, _ = trim_edges(resample(raw, sr), base.SR)
                # Limit each passage to the acoustic model's 30-second window.
                if len(pcm) / base.SR >= 29:
                    raise ValueError("单段超过 29 秒，请降低 --max-units")
                probe = project / "vo" / "_natural_probe.wav"
                sf.write(probe, pcm, base.SR, subtype="PCM_16")
                heard = base.core.transcribe(str(probe))
                sim = max(base.core.similarity(base.core.say_text(text), heard), base.sound_similarity(text, heard))
                if sim < .88:
                    raise ValueError(f"回译相似度 {sim:.2f}，稿件 {text}，识别 {heard}")
                a16 = base.to_16k_tmp(pcm, base.SR)
                aligned, cov, interp, homo = base.align_to_units(base.char_stream(asr, a16, len(pcm)/base.SR), expected)
                break
            except (ValueError, RuntimeError) as exc:
                error = exc
                print(f"[重试] 段 {i} 第 {attempt+1} 次：{exc}", flush=True)
        else:
            if len(group) > 1:
                middle = len(group) // 2
                pending[0:0] = [group[:middle], group[middle:]]
                i -= 1
                print("[调整] 将较长语段拆为两个完整语句组后重试。", flush=True)
                continue
            raise SystemExit(f"第 {i} 段未通过质检：{error}")
        if audio is None:
            audio = pcm
            offset = 0.0
        else:
            # A small inter-passage breath. Internal sentence pauses are generated by the model.
            offset = len(audio) / base.SR + .16
            audio, _ = soft_join(audio, pcm, base.SR, .16)
        words.extend({"word": u, "start": round(offset+s, 3), "end": round(offset+e, 3)}
                     for u, s, e in aligned)
        report.append(dict(passage=i, ref=args.ref, sim=round(sim, 3), cov=round(cov, 3),
                           interp=interp, homo=homo, duration=round(len(pcm)/base.SR, 3), text=text))
        print(f"[配音] 第 {i} 段 {len(pcm)/base.SR:.1f}s sim={sim:.2f}", flush=True)
    (project / "vo" / "_natural_probe.wav").unlink(missing_ok=True)
    # One gain for the whole narration preserves relative emphasis and breath dynamics.
    peak = float(np.max(np.abs(audio)))
    rms = float(np.sqrt(np.mean(audio ** 2)))
    gain = min(10 ** (-20 / 20) / max(rms, 1e-8), .94 / max(peak, 1e-8))
    audio = (audio * gain).astype(np.float32)
    sf.write(project / "vo" / "narration.wav", audio, base.SR, subtype="PCM_16")
    (project / "words.json").write_text(json.dumps(words, ensure_ascii=False, indent=2), encoding="utf-8")
    (project / "clone_report.json").write_text(json.dumps(dict(mode="connected-passages", ref=args.ref,
        duration=round(len(audio)/base.SR, 3), words=len(words), elapsed_s=round(time.time()-started, 1),
        passages=report), ensure_ascii=False, indent=2), encoding="utf-8")
    vm.build_timeline(project)
    print(f"完成 {len(audio)/base.SR:.2f}s，{len(report)} 个连续语段", flush=True)


if __name__ == "__main__":
    main()
