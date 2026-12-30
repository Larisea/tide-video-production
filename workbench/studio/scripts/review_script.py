"""Lightweight editorial diagnostics for the assistant's rewrite pass."""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import vm

FILLERS = ("众所周知", "显而易见", "在当今社会", "随着时代的发展", "赋能", "不可否认", "值得注意的是", "总而言之")

def review(lines):
    notes = []
    if len(vm.split_units(lines[0]["say"])) > 38:
        notes.append("开场偏长，检查能否更早提出具体问题。")
    for i, line in enumerate(lines, 1):
        text = line["say"]
        if len(vm.split_units(text)) > 52:
            notes.append(f"第 {i} 句信息偏密，检查是否适合拆成两个口语意群。")
        for filler in FILLERS:
            if filler in text:
                notes.append(f"第 {i} 句含书面套话“{filler}”，检查是否可以删去。")
        if i > 1 and text == lines[i-2]["say"]:
            notes.append(f"第 {i} 句与前一句重复。")
    return dict(lines=len(lines), units=sum(len(vm.split_units(l["say"])) for l in lines),
                sections=len({l["sec"] for l in lines}), notes=notes,
                editorial_checks=["开头是否兑现具体承诺", "段间是否有因果或对比", "术语是否解释",
                                  "结尾是否回扣", "事实与来源是否核对"])

def main():
    p = argparse.ArgumentParser()
    p.add_argument("project", type=Path)
    args = p.parse_args()
    lines = vm.parse_script_lines((args.project / "script.txt").read_text(encoding="utf-8-sig"))
    print(json.dumps(review(lines), ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
