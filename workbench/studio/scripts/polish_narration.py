"""Apply gentle, continuous gain emphasis to aligned phrases without cutting audio."""
import argparse
import json
import sys
from pathlib import Path
import numpy as np
import soundfile as sf
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import vm

def apply_emphasis(audio, sr, words, plan):
    if audio.ndim != 1:
        raise SystemExit("需要单声道旁白")
    envelope = np.zeros(len(audio), dtype=np.float32)
    tokens = [w["word"].lower() for w in words]
    applied = []
    for item in plan:
        needle = [u.lower() for u in vm.split_units(item["phrase"])]
        matches = [i for i in range(len(tokens)-len(needle)+1) if tokens[i:i+len(needle)] == needle]
        occurrence = item.get("occurrence", 1)
        if not needle or occurrence < 1 or len(matches) < occurrence:
            raise SystemExit(f"找不到重音词 {item['phrase']} 的第 {occurrence} 次出现")
        i = matches[occurrence-1]
        s, e = words[i]["start"], words[i+len(needle)-1]["end"]
        db = float(item["db"])
        if abs(db) > 2:
            raise SystemExit("单处增益应控制在 ±2dB 内")
        a, b = max(0, int((s-.09)*sr)), min(len(audio), int((e+.11)*sr))
        rise, fall = min(int(.09*sr), (b-a)//3), min(int(.11*sr), (b-a)//3)
        shape = np.ones(b-a, dtype=np.float32)
        shape[:rise] = .5 - .5*np.cos(np.linspace(0, np.pi, rise))
        shape[-fall:] = .5 + .5*np.cos(np.linspace(0, np.pi, fall))
        envelope[a:b] += db*shape
        applied.append(dict(phrase=item["phrase"], start=s, end=e, db=db))
    gain = 10 ** (np.clip(envelope, -2, 2)/20)
    out = audio*gain
    ceiling = min(1.0, .94/max(float(np.max(np.abs(out))), 1e-8))
    return out*ceiling, dict(phrases=applied, global_gain_db=round(20*np.log10(ceiling),2))

def main():
    p = argparse.ArgumentParser()
    p.add_argument("project", type=Path)
    p.add_argument("--plan", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    if args.output.exists():
        raise SystemExit("输出已存在，请选择新文件名")
    words = json.loads((args.project/"words.json").read_text(encoding="utf-8"))
    plan = json.loads(args.plan.read_text(encoding="utf-8"))
    audio, sr = sf.read(args.project/"vo/narration.wav", dtype="float32")
    out, report = apply_emphasis(audio, sr, words, plan)
    sf.write(args.output, out, sr, subtype="PCM_16")
    print(json.dumps(report, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
