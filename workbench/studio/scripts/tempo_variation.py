"""Modest, pitch-preserving tempo changes at verified quiet boundaries."""
import re
import subprocess

import numpy as np


def phrase_rate(text, kind, last=False):
    if kind == "question":
        return .96
    if last or re.search(r"结尾|回头看|总结|这就是|记住", text):
        return .975
    if re.search(r"关键|重点|真正|最麻烦|区别|[一二三四五六七八九十]+度|[一二三四五六七八九十]+倍", text):
        return .965
    if re.search(r"现在|接着|打开|播放|重新构建|拉远|先看", text):
        return 1.035
    return 1.0


def stretch(audio, sr, rate, executable):
    if rate == 1:
        return audio.copy()
    command = [executable, "-hide_banner", "-loglevel", "error", "-f", "f32le",
               "-ar", str(sr), "-ac", "1", "-i", "pipe:0", "-af", f"atempo={rate}",
               "-f", "f32le", "-ar", str(sr), "-ac", "1", "pipe:1"]
    result = subprocess.run(command, input=audio.astype("<f4").tobytes(),
                            capture_output=True, check=True)
    return np.frombuffer(result.stdout, dtype="<f4").copy()


def vary_tempo(audio, sr, words, lines, boundaries, quiet_span):
    import imageio_ffmpeg
    executable = imageio_ffmpeg.get_ffmpeg_exe()
    # Only cut inside a measured quiet interval. Never split a voiced word.
    cuts = [(0, -1, "start")]
    for i, kind in boundaries(lines):
        if kind not in ("sentence", "chapter", "question", "emphasis"):
            continue
        span = quiet_span(audio, sr, words[i]["end"], words[i+1]["start"])
        if span is None:
            continue
        sample = (span[0]+span[1])//2
        if sample-cuts[-1][0] >= 2*sr and len(audio)-sample >= 2*sr:
            cuts.append((sample, i, kind))
    cuts.append((len(audio), len(words)-1, "end"))
    chunks, segments, offset = [], [], 0
    for n in range(1, len(cuts)):
        left, prev_word, _ = cuts[n-1]
        right, last_word, kind = cuts[n]
        text = "".join(w["word"] for w in words[prev_word+1:last_word+1])
        rate = phrase_rate(text, kind, last=n == len(cuts)-1)
        part = stretch(audio[left:right], sr, rate, executable)
        if not len(part):
            raise ValueError("变速输出为空")
        chunks.append(part)
        segments.append(dict(left=left, right=right, output=offset, length=len(part), rate=rate))
        offset += len(part)
    output = np.concatenate(chunks)
    # Suppress clicks only at the quiet joins.
    fade = round(.004*sr)
    for segment in segments[1:]:
        cut = segment["output"]
        f = min(fade, cut, len(output)-cut)
        if f:
            output[cut-f:cut] *= np.linspace(1, 0, f, dtype=np.float32)
            output[cut:cut+f] *= np.linspace(0, 1, f, dtype=np.float32)
    def remap(t):
        sample = max(0, min(len(audio), round(t*sr)))
        for seg in segments:
            if sample <= seg["right"]:
                ratio = (sample-seg["left"])/(seg["right"]-seg["left"])
                return (seg["output"]+ratio*seg["length"])/sr
        return len(output)/sr
    mapped = [dict(w, start=round(remap(w["start"]), 4), end=round(remap(w["end"]), 4))
              for w in words]
    report = [dict(start=round(s["left"]/sr, 3), end=round(s["right"]/sr, 3),
                   rate=s["rate"]) for s in segments]
    return output, mapped, report
