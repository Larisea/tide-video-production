"""稿件解析与时间轴转换，供配音和 Remotion 共用。"""
import argparse
import json
import re
from pathlib import Path


def split_units(text):
    return re.findall(r"[A-Za-z0-9][A-Za-z0-9.\-']*|[\u3400-\u9fff]", text)


def parse_script_lines(script_text):
    lines = []
    section = None
    for raw in script_text.splitlines():
        text = raw.strip()
        if not text or text.startswith("#"):
            continue
        if text.startswith("[") and text.endswith("]"):
            section = text[1:-1]
            continue
        if text.startswith("@gap"):
            raise ValueError("请用句末 | 秒数 表示停顿，或在导出的音频中单独编辑空档")
        pause = 0.4
        match = re.search(r"\|\s*([0-9.]+)\s*$", text)
        if match:
            pause = float(match.group(1))
            text = text[:match.start()].strip()
        keywords = re.findall(r"\*([^*]+)\*", text)
        text = re.sub(r"\*([^*]+)\*", r"\1", text)
        say = re.sub(r"\{([^=>]+)=>([^}]+)\}", r"\1", text)
        show = re.sub(r"\{([^=>]+)=>([^}]+)\}", r"\2", text)
        lines.append(dict(sec=section, say=say, show=show, pause=pause, keywords=keywords))
    if not lines:
        raise ValueError("稿件没有可朗读的句子")
    return lines


def project_dir(value):
    path = Path(value).resolve()
    if not path.is_dir():
        raise ValueError(f"项目目录不存在：{path}")
    return path


def build_timeline(project):
    project = project_dir(project)
    script = parse_script_lines((project / "script.txt").read_text(encoding="utf-8-sig"))
    words = json.loads((project / "words.json").read_text(encoding="utf-8-sig"))
    lines, keywords, sections = [], [], {}
    cursor = 0
    for index, line in enumerate(script):
        units = split_units(line["say"])
        selected = words[cursor:cursor + len(units)]
        if not units or [w["word"].lower() for w in selected] != [u.lower() for u in units]:
            raise ValueError(f"第 {index + 1} 句与声学时间戳不匹配")
        cursor += len(units)
        start, end = selected[0]["start"], selected[-1]["end"]
        if end <= start or (lines and start < lines[-1]["start"]):
            raise ValueError("时间戳顺序错误")
        for keyword in line["keywords"]:
            key_units = split_units(keyword)
            for offset in range(len(units) - len(key_units) + 1):
                if key_units and [u.lower() for u in units[offset:offset+len(key_units)]] == [u.lower() for u in key_units]:
                    keywords.append(dict(line=index, word=keyword, t=selected[offset]["start"],
                                         e=selected[offset+len(key_units)-1]["end"]))
                    break
        lines.append(dict(i=index, sec=line["sec"], start=start, end=end, say=line["say"],
                          show=line["show"], pause=line["pause"], words=selected, real=True))
        section = line["sec"] or "正文"
        if section not in sections:
            sections[section] = dict(start=start, end=end, first=index, last=index)
        else:
            sections[section].update(end=end, last=index)
    if cursor != len(words):
        raise ValueError("时间戳包含未匹配的词")
    result = dict(fps=30, total=max(w["end"] for w in words), lines=lines,
                  sections=sections, keywords=keywords, _source="acoustic timestamps")
    (project / "timeline.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("project")
    build_timeline(parser.parse_args().project)
