"""One voice-clone generation for an entire script, with separate ASR-only windows."""
import argparse
import json
import time
from pathlib import Path
import numpy as np
import soundfile as sf
import torch
import tts_clone as base
from tts_natural import resample, trim_edges, sentence_text
import vm

STYLE = ("用自然的中文知识短视频口播方式讲述。像在和观众交流，语速有起伏，"
         "句内连贯，问题略微上扬，关键词适度重读，段落转换留出自然呼吸，"
         "保持同一个人的音色和音量，避免播报腔。")

def window_boundaries(pcm, sr, target=20):
    """Pick quiet locations for analysis only. The output audio is never cut."""
    points, pos = [0], 0
    while (len(pcm)-pos)/sr > 27:
        center = pos + target*sr
        lo, hi = max(pos+12*sr, center-2*sr), min(len(pcm)-3*sr, center+2*sr)
        step = int(.02*sr)
        candidates = range(int(lo), int(hi), step)
        half = int(.12*sr)
        cut = min(candidates, key=lambda x: float(np.mean(pcm[max(0,x-half):x+half]**2)))
        points.append(cut)
        pos = cut
    return [*points, len(pcm)]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project", type=Path)
    ap.add_argument("--ref", default="平稳直叙")
    ap.add_argument("--no-style", action="store_true")
    ap.add_argument("--style-file", type=Path, help="自然语言韵律指令文件")
    ap.add_argument("--temperature", type=float, default=.8)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--reuse-raw", action="store_true")
    ap.add_argument("--split-section", help="长稿超出模型上下文时，在指定章节开始处合成第二段")
    args = ap.parse_args()
    if not .1 <= args.temperature <= 1.5:
        raise SystemExit("temperature 应在 0.1–1.5 之间")
    if args.style_file:
        raise SystemExit("官方 Qwen Base 克隆不支持 style-file，请通过参考音和节奏处理调整表达。")
    style = None
    torch.manual_seed(args.seed)
    np.random.seed(args.seed % (2**32))
    p = vm.project_dir(args.project)
    if any((p / f).exists() for f in ("words.json", "vo/narration.wav")):
        raise SystemExit("已有成品，请使用新目录。")
    lines = vm.parse_script_lines((p/"script.txt").read_text(encoding="utf-8-sig"))
    text = "".join(sentence_text(l["say"]) for l in lines)
    expected = [u for l in lines for u in vm.split_units(l["say"])]
    manifest = json.loads(base.MANIFEST.read_text(encoding="utf-8"))
    refs = {s["name"]: base.ROOT/s["wav"] for s in manifest["samples"] if s["role"] != "room_tone"}
    if args.ref not in refs:
        raise SystemExit("参考音不存在")
    (p/"vo").mkdir(exist_ok=True)
    raw_path = p/"vo/raw_continuous.wav"
    if args.reuse_raw:
        pcm, sr = sf.read(raw_path, dtype="float32")
        if sr != base.SR or pcm.ndim != 1:
            raise SystemExit("原始音频格式错误")
    else:
        cache = json.loads(base.REF_CACHE.read_text(encoding="utf-8")) if base.REF_CACHE.exists() else {}
        ref_text = base.ref_text_of(args.ref, refs[args.ref], cache)
        started = time.time()
        groups = [lines]
        if args.split_section:
            cut = next((i for i,l in enumerate(lines) if l["sec"] == args.split_section), None)
            if cut is None or cut == 0:
                raise SystemExit("找不到有效的长稿分界章节")
            groups = [lines[:cut], lines[cut:]]
        parts = []
        with base.core.GPU:
            model = base.core.tts_model()
            for i, group in enumerate(groups):
                part_text = "".join(sentence_text(l["say"]) for l in group)
                wavs, sr = model.generate_voice_clone(
                    text=part_text, language="Chinese", ref_audio=str(refs[args.ref]), ref_text=ref_text,
                    non_streaming_mode=True, temperature=args.temperature, top_p=.9, max_new_tokens=1900,
                    **({"instruct": style} if style else {}))
                part, _ = trim_edges(resample(base.core.to_np(wavs[0]), int(sr)), base.SR)
                if len(part)/base.SR >= 82:
                    raise SystemExit("语段接近模型时长上限，请检查分界章节。")
                sf.write(p/"vo"/f"raw-part-{i+1:02}.wav", part, base.SR, subtype="PCM_16")
                parts.append(part)
        pcm = parts[0] if len(parts)==1 else np.concatenate(
            [parts[0], np.zeros(round(.22*base.SR), dtype=np.float32), parts[1]])
        if len(pcm)/base.SR < 3:
            raise SystemExit("合成输出过短")
        sf.write(raw_path, pcm, base.SR, subtype="PCM_16")
        print(f"一次合成 {len(pcm)/base.SR:.2f}s，用时 {time.time()-started:.0f}s", flush=True)
        base.core._tts = None
        del model, wavs
        torch.cuda.empty_cache()
    # These windows are solely for Whisper's context limit. The output waveform is untouched.
    a16 = base.to_16k_tmp(pcm, base.SR)
    sr16 = 16000
    cuts = window_boundaries(a16, sr16)
    asr = base.get_asr()
    stream = []
    for left, right in zip(cuts, cuts[1:]):
        part = a16[left:right]
        stream.extend((c, s+left/sr16, e+left/sr16)
                      for c,s,e in base.char_stream(asr, part, len(part)/sr16))
    aligned, cov, interp, homo = base.align_to_units(stream, expected, min_coverage=.92)
    # A whole-script alignment catches truncation and preserves original audio continuity.
    if not aligned or aligned[-1][2] < .75 * len(pcm)/base.SR:
        raise SystemExit("尾句时间异常，保留原始音频供检查。")
    peak = float(np.max(np.abs(pcm)))
    rms = float(np.sqrt(np.mean(pcm**2)))
    gain = min(10**(-20/20)/max(rms,1e-8), .94/max(peak,1e-8))
    sf.write(p/"vo/narration.wav", pcm*gain, base.SR, subtype="PCM_16")
    words = [dict(word=u, start=round(s,3), end=round(e,3)) for u,s,e in aligned]
    (p/"words.json").write_text(json.dumps(words, ensure_ascii=False, indent=2), encoding="utf-8")
    (p/"clone_report.json").write_text(json.dumps(dict(mode="section-split" if args.split_section else "single-generation", ref=args.ref,
        style=style, temperature=args.temperature, seed=args.seed, duration=round(len(pcm)/base.SR,3),
        words=len(words), cov=round(cov,3), interp=interp, homo=homo, synth_calls=2 if args.split_section else 1,
        analysis_windows=len(cuts)-1), ensure_ascii=False, indent=2), encoding="utf-8")
    vm.build_timeline(p)
    print(f"对齐覆盖 {cov:.1%}，{len(words)} 个时间戳，音频仅一次合成。", flush=True)

if __name__ == "__main__":
    main()
