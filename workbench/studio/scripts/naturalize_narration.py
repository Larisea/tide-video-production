"""Adjust quiet phrase boundaries and selective emphasis while preserving speech."""
import argparse
import json
import re
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import vm
from polish_narration import apply_emphasis
from tempo_variation import vary_tempo

UNIT = re.compile(r"[A-Za-z0-9][A-Za-z0-9.\-']*|[\u3400-\u9fff]")


def boundaries(lines):
    """Return boundaries in the same token coordinates used by words.json."""
    tokens = []
    for line in lines:
        text = line["say"]
        matches = list(UNIT.finditer(text))
        for i, match in enumerate(matches):
            end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
            tokens.append((match.group(), text[match.end():end], line["sec"], i == len(matches)-1))
    result = []
    for i, (_, punctuation, section, last) in enumerate(tokens[:-1]):
        next_section = tokens[i+1][2]
        if last and section != next_section:
            kind = "chapter"
        elif any(c in punctuation for c in "？?"):
            kind = "question"
        elif any(c in punctuation for c in "！!"):
            kind = "emphasis"
        elif any(c in punctuation for c in "。"):
            kind = "sentence"
        elif any(c in punctuation for c in "：:；;"):
            kind = "lead"
        elif any(c in punctuation for c in "，,") and tokens[i+1][0] in ("可", "但", "不", "所", "而", "却"):
            kind = "turn"
        elif last:
            kind = "sentence"
        else:
            continue
        result.append((i, kind))
    return result


def automatic_plan(lines):
    """Use marked words first, then a small number of explicit discourse cues."""
    candidates = []
    for line in lines:
        candidates.extend(line["keywords"])
        for match in re.finditer(r"(?:关键|重点|真正|最重要|最麻烦|区别|结果|意味着|核心|记住|注意|其实|不过|但是)[\u3400-\u9fff]{0,5}", line["say"]):
            candidates.append(match.group())
    text = "".join(line["say"] for line in lines)
    chosen, seen = [], set()
    for phrase in candidates:
        if phrase in seen or len(vm.split_units(phrase)) < 2 or text.count(phrase) != 1:
            continue
        seen.add(phrase)
        chosen.append({"phrase": phrase, "db": 0.9 if len(chosen) % 2 else 1.1})
        if len(chosen) == 10:
            break
    return chosen


def quiet_span(audio, sr, start, end, threshold_db=-43):
    """Find the longest quiet run between aligned words, using 10 ms RMS frames."""
    a, b = max(0, round(start*sr)), min(len(audio), round(end*sr))
    frame = max(1, round(.01*sr))
    if b-a < 6*frame:
        return None
    n = (b-a)//frame
    block = audio[a:a+n*frame].reshape(n, frame)
    quiet = np.mean(block.astype(np.float64)**2, axis=1) < 10**(threshold_db/10)
    edges = np.diff(np.r_[False, quiet, False].astype(np.int8))
    starts, ends = np.flatnonzero(edges == 1), np.flatnonzero(edges == -1)
    if not len(starts):
        return None
    k = int(np.argmax(ends-starts))
    if ends[k]-starts[k] < 6:
        return None
    return a+int(starts[k])*frame, a+int(ends[k])*frame


def naturalize(audio, sr, words, lines, plan):
    if audio.ndim != 1:
        raise ValueError("需要单声道旁白")
    expected = [u.lower() for line in lines for u in vm.split_units(line["say"])]
    if expected != [w["word"].lower() for w in words]:
        raise ValueError("稿件与时间戳不匹配")
    input_seconds = len(audio)/sr
    audio, words, tempo = vary_tempo(audio, sr, words, lines, boundaries, quiet_span)
    # Durations refer to the quiet portion of a boundary. Breaths and voiced
    # material are never selected for editing.
    targets = {"chapter": .29, "question": .22, "emphasis": .19,
               "lead": .16, "turn": .12, "sentence": .15}
    edits, details = [], []
    for i, kind in boundaries(lines):
        span = quiet_span(audio, sr, words[i]["end"], words[i+1]["start"])
        if span is None:
            continue
        a, b = span
        duration = (b-a)/sr
        delta = targets[kind] - duration
        if abs(delta) < .035:
            continue
        # Keep a quiet margin on both sides and limit each edit.
        delta = max(-.055, min(.16 if kind == "chapter" else .12, delta))
        count = round(delta*sr)
        center = (a+b)//2
        if count < 0:
            count = -min(-count, max(0, b-a-round(.05*sr)))
        if not count:
            continue
        left = center if count > 0 else center-(-count)//2
        right = left if count > 0 else left-count
        edits.append((left, right, max(0, count)))
        details.append(dict(after_word=i, kind=kind, quiet_seconds=round(duration, 3),
                            change_seconds=round((max(0,count)-(right-left))/sr, 3)))
    fade = round(.005*sr)
    # Rebuild with fades at both edges using an independent working buffer.
    working = audio.copy()
    for _, right, _ in edits:
        f = min(fade, len(working)-right)
        if f:
            working[right:right+f] *= np.linspace(0, 1, f, dtype=np.float32)
    chunks, cursor = [], 0
    for left, right, pad in edits:
        chunk = working[cursor:left].copy()
        f = min(fade, len(chunk))
        if f:
            chunk[-f:] *= np.linspace(1, 0, f, dtype=np.float32)
        chunks.append(chunk)
        if pad:
            chunks.append(np.zeros(pad, dtype=np.float32))
        cursor = right
    chunks.append(working[cursor:])
    out = np.concatenate(chunks)
    def remap(t):
        sample = round(t*sr)
        shift = 0
        for left, right, pad in edits:
            if sample >= right:
                shift += pad-(right-left)
            elif sample > left:
                return (left+shift)/sr
            else:
                break
        return (sample+shift)/sr
    mapped = [dict(w, start=round(remap(w["start"]), 4), end=round(remap(w["end"]), 4)) for w in words]
    out, emphasis = apply_emphasis(out, sr, mapped, plan)
    return out, mapped, dict(input_seconds=round(input_seconds, 3),
                              output_seconds=round(len(out)/sr, 3),
                              tempo_segments=tempo, pause_edits=details, emphasis=emphasis)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("project", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--words-output", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    if any(p.exists() for p in (args.output, args.words_output, args.report)):
        raise SystemExit("输出已存在，请使用新文件")
    project = args.project
    lines = vm.parse_script_lines((project/"script.txt").read_text(encoding="utf-8-sig"))
    words = json.loads((project/"words.json").read_text(encoding="utf-8-sig"))
    plan_file = project/"prosody-plan.json"
    plan = json.loads(plan_file.read_text(encoding="utf-8-sig")) if plan_file.exists() else automatic_plan(lines)
    audio, sr = sf.read(project/"vo/narration.wav", dtype="float32")
    out, mapped, report = naturalize(audio, sr, words, lines, plan)
    sf.write(args.output, out, sr, subtype="PCM_16")
    args.words_output.write_text(json.dumps(mapped, ensure_ascii=False, indent=2), encoding="utf-8")
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"节奏调整 {len(report['pause_edits'])} 处，重音 {len(plan)} 处，输出 {report['output_seconds']} 秒")


if __name__ == "__main__":
    main()
