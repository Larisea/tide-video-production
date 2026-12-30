"""本地知识视频制作入口。所有生成文件写入指定项目或 pilot 的生成目录。"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import vm
import bookends
from safe_zones import PROFILES

ROOT = Path(__file__).resolve().parent
PILOT = ROOT.parent / "pilot"
DEFAULT_KIT = ROOT.parent / "tools" / "qwen-tts"
KIT = Path(os.environ.get("QWEN_TTS_ROOT", DEFAULT_KIT))


def kit_python():
    if os.environ.get("TIDE_PYTHON"):
        return os.environ["TIDE_PYTHON"]
    python = KIT / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if not python.is_file():
        raise SystemExit("找不到 Qwen 环境。请设置 QWEN_TTS_ROOT 指向已安装的克隆包。")
    return str(python)


def node_binary():
    local = ROOT.parent / "tools" / "node" / "node.exe"
    return os.environ.get("NODE_BINARY") or (str(local) if local.is_file() else shutil.which("node"))


def browser_binary():
    override = os.environ.get("CHROME_PATH")
    if override:
        if not Path(override).is_file():
            raise SystemExit("CHROME_PATH 指向的浏览器不存在")
        return override
    book = ROOT / "templates/tide-bookends"
    node = node_binary()
    if not node:
        raise SystemExit("请先安装 Node.js")
    browser = subprocess.check_output(
        [node, "-e", "process.stdout.write(require('playwright').chromium.executablePath())"],
        cwd=book, text=True).strip()
    if not Path(browser).is_file():
        raise SystemExit("找不到 Chromium，请先运行 bootstrap.py")
    return browser


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def new_project(path):
    path = path.resolve()
    path.mkdir(parents=True, exist_ok=False)
    for name in ("brief.md", "script.txt", "style.json", "cover.json"):
        shutil.copyfile(ROOT / "templates" / name, path / name)
    write_json(path / "visuals.json", {})
    (path / "sources.md").write_text("# 资料来源与核对日期\n", encoding="utf-8")
    print(path)


def voice(project, by_scene, legacy=False, passages=False):
    script = "tts_clone.py" if legacy or by_scene else ("tts_natural.py" if passages else "tts_continuous.py")
    command = [kit_python(), str(ROOT / "scripts" / script), str(project.resolve())]
    if by_scene:
        command.append("--ref-by-scene")
    continuous = script == "tts_continuous.py"
    style_file = project / "voice-style.txt"
    if continuous and style_file.is_file():
        command.extend(["--style-file", str(style_file.resolve())])
    reference_file = project / "voice-reference.txt"
    if continuous and reference_file.is_file():
        reference = reference_file.read_text(encoding="utf-8-sig").strip()
        if reference:
            command.extend(["--ref", reference])
    split_file = project / "voice-split-section.txt"
    if continuous and split_file.is_file():
        section = split_file.read_text(encoding="utf-8-sig").strip()
        if section:
            command.extend(["--split-section", section])
    subprocess.run(command, check=True)
    if continuous:
        naturalize_voice(project)
    vm.build_timeline(project)


def naturalize_voice(project):
    """Run the default rhythm pass and keep the original audio and alignment."""
    project = project.resolve()
    vo = project / "vo"
    backups = [vo / "narration-synthesis.wav", project / "words-synthesis.json",
               project / "voice-natural-report.json"]
    if any(path.exists() for path in backups):
        raise SystemExit("已有节奏处理记录，请使用 refine-voice 创建新目录。")
    with tempfile.TemporaryDirectory(prefix="voice-pass-", dir=project) as temp:
        temp = Path(temp)
        audio, words, report = temp / "audio.wav", temp / "words.json", temp / "report.json"
        subprocess.run([kit_python(), str(ROOT / "scripts" / "naturalize_narration.py"),
                        str(project), "--output", str(audio), "--words-output", str(words),
                        "--report", str(report)], check=True)
        shutil.copyfile(vo / "narration.wav", backups[0])
        shutil.copyfile(project / "words.json", backups[1])
        shutil.copyfile(report, backups[2])
        shutil.copyfile(audio, vo / "narration.wav")
        shutil.copyfile(words, project / "words.json")
    vm.build_timeline(project)


def refine_voice(source, destination):
    """Create a voice-only revision of an existing project without overwriting it."""
    source = vm.project_dir(source)
    destination = destination.resolve()
    synthesis_audio = source / "vo" / "narration-synthesis.wav"
    synthesis_words = source / "words-synthesis.json"
    if synthesis_audio.is_file() and synthesis_words.is_file():
        audio, words = synthesis_audio, synthesis_words
    else:
        audio = source / "vo" / "narration-unpolished.wav"
        if not audio.is_file():
            audio = source / "vo" / "narration.wav"
        words = source / "words.json"
    if not audio.is_file() or not words.is_file() or not (source / "script.txt").is_file():
        raise SystemExit("源项目缺少稿件、旁白或时间戳。")
    destination.mkdir(parents=True, exist_ok=False)
    (destination / "vo").mkdir()
    for name in ("script.txt", "brief.md", "style.json", "cover.json", "visuals.json",
                 "prosody-plan.json", "voice-style.txt", "voice-reference.txt"):
        if (source / name).is_file():
            shutil.copyfile(source / name, destination / name)
    shutil.copyfile(audio, destination / "vo" / "narration.wav")
    shutil.copyfile(words, destination / "words.json")
    naturalize_voice(destination)
    print(f"旁白修订已写入 {destination}")


def timecode(frame, fps):
    ms = round(frame * 1000 / fps)
    return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"


def final_subtitles(props, destination):
    """Write a separate SRT aligned with the bookended final video."""
    cues = props.get("cues", [])
    if not cues:
        return
    offset = bookends.INTRO_SECONDS * 30
    content = "\n\n".join(
        f"{i + 1}\n{timecode(c['start'] + offset, 30)} --> {timecode(c['end'] + offset, 30)}\n{c['text']}"
        for i, c in enumerate(cues))
    try:
        with destination.open("x", encoding="utf-8-sig") as f:
            f.write(content + "\n")
    except FileExistsError:
        print(f"保留已有字幕：{destination}")


def cover_config(project):
    """Validate the episode's cover copy and resolve its optional local artwork."""
    path = project / "cover.json"
    if not path.is_file():
        return None, None
    config = read_json(path)
    for key in ("series", "titleA", "titleB", "deck", "issue"):
        if not isinstance(config.get(key), str) or not config[key].strip():
            raise SystemExit(f"请在 {path} 中填写封面字段 {key}")
        config[key] = config[key].strip()
    if config.get("theme") not in ("white", "dark", "light", "alert"):
        raise SystemExit("封面 theme 必须为 white、dark、light 或 alert")
    art = config.get("art") or ""
    if not isinstance(art, str):
        raise SystemExit("封面 art 应为项目内图片路径或空字符串")
    source = (project / art).resolve() if art else None
    if source:
        if not source.is_relative_to(project.resolve()) or not source.is_file():
            raise SystemExit(f"找不到项目内的封面插画：{art}")
        if source.suffix.lower() not in (".png", ".jpg", ".jpeg", ".webp"):
            raise SystemExit("封面插画支持 PNG、JPEG 和 WebP")
    return {key: config[key] for key in ("series", "titleA", "titleB", "deck", "theme", "issue")}, source


def prepare(project, slug, seconds=None, platform="universal"):
    if not slug or any(c not in "abcdefghijklmnopqrstuvwxyz0123456789-" for c in slug):
        raise SystemExit("slug 仅可使用小写字母、数字和连字符")
    project = vm.project_dir(project)
    timeline = vm.build_timeline(project)
    audio = project / "vo" / "narration.wav"
    if not audio.is_file():
        raise SystemExit("缺少 vo/narration.wav")
    destination = PILOT / "public" / "episodes" / slug
    if destination.exists():
        raise SystemExit("该集目录已存在，请使用新的 slug 以保留现有产物。")
    cover, cover_art = cover_config(project)
    fps = timeline["fps"]
    total = max(1, int(timeline["total"] * fps + 0.9999) + 12)
    if seconds is not None:
        requested = round(seconds * fps)
        if requested < total:
            raise SystemExit(f"旁白与收尾需要至少 {total / fps:.2f} 秒，请缩短稿件。")
        total = requested
    visuals = read_json(project / "visuals.json") if (project / "visuals.json").is_file() else {}
    sections = []
    for name, section in timeline["sections"].items():
        visual = visuals.get(name, {})
        sections.append(dict(label=name, title=visual.get("title", name),
                             nodes=visual.get("nodes", []), start=max(0, int(section["start"] * fps))))
    if sections:
        sections[0]["start"] = 0
    cues = []
    for line in timeline["lines"]:
        start = max(0, int(line["start"] * fps))
        end = min(total, max(start + 1, round(line["end"] * fps)))
        if cues and cues[-1]["end"] > start:
            cues[-1]["end"] = start
        cues.append(dict(start=start, end=end, text=line["show"]))
    if any(c["end"] <= c["start"] for c in cues):
        raise SystemExit("字幕时间重叠，请检查时间戳")
    destination.mkdir(parents=True)
    shutil.copyfile(audio, destination / "narration.wav")
    if cover:
        cover["art"] = None
        if cover_art:
            art_name = "cover-art" + cover_art.suffix.lower()
            shutil.copyfile(cover_art, destination / art_name)
            cover["art"] = f"episodes/{slug}/{art_name}"
        write_json(destination / "cover-config.json", cover)
    props = dict(asset=f"episodes/{slug}/narration.wav", duration=total, chapters=sections,
                 cues=cues, platform=platform)
    write_json(destination / "episode.json", props)
    srt = "\n\n".join(f"{i+1}\n{timecode(c['start'], fps)} --> {timecode(c['end'], fps)}\n{c['text']}"
                       for i, c in enumerate(cues))
    (destination / "字幕.srt").write_text(srt + "\n", encoding="utf-8-sig")
    print(destination)


def render_cover(slug, layout="portrait", test=False, reuse=False):
    if not slug or any(c not in "abcdefghijklmnopqrstuvwxyz0123456789-" for c in slug):
        raise SystemExit("无效 slug")
    episode = PILOT / "public" / "episodes" / slug
    config = episode / "cover-config.json"
    if not config.is_file():
        raise SystemExit("该集没有封面配置，请先准备包含 cover.json 的项目")
    node = node_binary()
    if not node:
        raise SystemExit("请安装 Node.js 或设置 NODE_BINARY")
    output = ROOT / "renders"
    output.mkdir(exist_ok=True)
    layouts = ("portrait", "landscape") if layout == "both" else (layout,)
    for size in layouts:
        file = output / f"{slug}-cover-{size}.png"
        if file.exists():
            if reuse or layout == "both":
                print(f"保留已有封面：{file}")
                continue
            raise SystemExit(f"封面已存在，请先移走或使用新集名：{file}")
        composition = "TideCoverPortrait" if size == "portrait" else "TideCoverLandscape"
        with tempfile.TemporaryDirectory(prefix="cover-", dir=output) as temp:
            props = Path(temp) / "props.json"
            write_json(props, {"cover": read_json(config)})
            subprocess.run([node, str(PILOT / "node_modules/@remotion/cli/remotion-cli.js"),
                            "still", "src/tide-covers-index.tsx", composition, str(file),
                            f"--props={props}", f"--browser-executable={browser_binary()}", *(["--is-production=false"] if test else [])],
                           cwd=PILOT, check=True)
        print(file)


def render(slug, picture, test=False, use_bookends=True):
    if not slug or any(c not in "abcdefghijklmnopqrstuvwxyz0123456789-" for c in slug):
        raise SystemExit("无效 slug")
    episode = PILOT / "public" / "episodes" / slug
    props = episode / "episode.json"
    if not props.is_file():
        raise SystemExit("请先运行 prepare")
    node = node_binary()
    if not node:
        raise SystemExit("请安装 Node.js 或设置 NODE_BINARY")
    output = ROOT / "renders"
    output.mkdir(exist_ok=True)
    file = output / f"{slug}{'-picture' if picture else ''}.mp4"
    if file.exists():
        raise SystemExit(f"输出已存在，请先移走或使用新的集名：{file}")
    if not picture and (episode / "cover-config.json").is_file():
        render_cover(slug, "portrait", test, reuse=True)
    with tempfile.TemporaryDirectory(prefix="remotion-", dir=output) as temp:
        temp = Path(temp)
        render_props = props
        if picture:
            render_props = temp / "props.json"
            write_json(render_props, {**read_json(props), "pictureOnly": True})
        with_bookends = use_bookends and not picture
        body_file = temp / "body.mp4" if with_bookends else file
        subprocess.run([node, str(PILOT / "node_modules/@remotion/cli/remotion-cli.js"),
                        "render", "src/episode-index.tsx", "KnowledgeEpisode", str(body_file),
                        f"--props={render_props}", f"--browser-executable={browser_binary()}", "--codec=h264", "--crf=18",
                        *(["--muted"] if picture else []),
                        *(["--is-production=false"] if test else [])],
                       cwd=PILOT, check=True)
        if with_bookends:
            cover = output / f"{slug}-cover-portrait.png"
            if not cover.is_file():
                cover = ROOT.parent / "branding/tide/background-portrait-branded.png"
                print("旧项目没有主题封面，片头将衔接品牌底图。")
            episode_props = read_json(props)
            duration = episode_props["duration"] / 30
            bookends.assemble(body_file, cover, file, duration, node)
            final_subtitles(episode_props, output / f"{slug}-final.srt")
    print(file)


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("doctor")
    styles = sub.add_parser("styles")
    styles.add_argument("--query", default="")
    review = sub.add_parser("review")
    review.add_argument("project", type=Path)
    for command in ("new", "voice", "timeline"):
        p = sub.add_parser(command)
        p.add_argument("project", type=Path)
        if command == "voice":
            p.add_argument("--by-scene", action="store_true", help="旧版逐句切换参考音")
            p.add_argument("--legacy", action="store_true", help="使用旧版逐句合成")
            p.add_argument("--passages", action="store_true", help="显式使用分段合成")
    p = sub.add_parser("refine-voice", help="用已有旁白创建节奏修订项目")
    p.add_argument("source", type=Path)
    p.add_argument("destination", type=Path)
    p = sub.add_parser("prepare")
    p.add_argument("project", type=Path)
    p.add_argument("slug")
    p.add_argument("--seconds", type=float, help="指定成片长度，保留旁白与收尾空间")
    p.add_argument("--platform", choices=PROFILES, default="universal",
                   help="竖屏安全区，默认跨平台保守版")
    p = sub.add_parser("render")
    p.add_argument("slug")
    p.add_argument("--picture", action="store_true")
    p.add_argument("--no-bookends", action="store_true", help="仅导出正文，跳过潮序片头片尾")
    p.add_argument("--test", action="store_true", help="测试渲染，不计入生产用量")
    p = sub.add_parser("cover")
    p.add_argument("slug")
    p.add_argument("--layout", choices=("portrait", "landscape", "both"), default="portrait")
    p.add_argument("--test", action="store_true", help="测试渲染，不计入生产用量")
    args = parser.parse_args()
    if args.command == "doctor":
        print(json.dumps(dict(kit=str(KIT), python=(KIT / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")).is_file(),
                              core=(KIT / "程序/core.py").is_file(), remotion=(PILOT / "node_modules/@remotion/cli").is_dir(),
                              references=(ROOT / "voice_samples/ref_texts.json").is_file() and (ROOT / "voice_samples/voice.wav").is_file(),
                              node=bool(node_binary())),
                         ensure_ascii=False, indent=2))
    elif args.command == "styles":
        styles = read_json(ROOT / "atlas/styles.json")
        for style in styles:
            if args.query.lower() in json.dumps(style, ensure_ascii=False).lower():
                print(style.get("key"), style.get("name"), style.get("look", ""))
    elif args.command == "new":
        new_project(args.project)
    elif args.command == "review":
        subprocess.run([sys.executable, str(ROOT / "scripts/review_script.py"), str(args.project)], check=True)
    elif args.command == "voice":
        voice(args.project, args.by_scene, args.legacy, args.passages)
    elif args.command == "refine-voice":
        refine_voice(args.source, args.destination)
    elif args.command == "timeline":
        vm.build_timeline(args.project)
    elif args.command == "prepare":
        prepare(args.project, args.slug, args.seconds, args.platform)
    elif args.command == "render":
        render(args.slug, args.picture, args.test, not args.no_bookends)
    elif args.command == "cover":
        render_cover(args.slug, args.layout, args.test)


if __name__ == "__main__":
    main()
