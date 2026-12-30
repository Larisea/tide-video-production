---
name: tide-video-production
description: 制作潮序 TIDE 中文知识短视频。用户提供主题、已有稿件或项目时，用本技能完成资料核对、口播、配音、字幕、封面、动效、片头片尾和成片验收。
metadata:
  short-description: 潮序知识视频本地制作工作台
  version: "2.0.0"
---

# 潮序知识视频制作

技能目录的 `workbench/` 是随附的本地制作工程。先读取 [工作台说明](workbench/README.md) 和 [安装说明](README.md)。工作台以自身目录为根，不依赖原作者的盘符。用户已有项目时优先保留其配置和已交付版本。

## 开始前

1. 确认工作台路径，运行 `python doctor.py` 检查环境。缺少依赖时按 README 执行安装。模型下载需要网络和磁盘空间，参考音由用户在本机提供并确认授权。诊断通过后可运行 `python run.py smoke` 验证完整链路。
2. 从主题确定观众、核心问题和结论。查证可变或不确定事实，保存来源链接、日期和相关论点。涉及当前数据时优先核对原始来源。
3. 默认输出竖屏。用户明确指定风格、时长、画幅或平台时遵循要求。按 [编导与画面](references/editorial-visual.md) 和 [安全区](references/safe-zones.json) 排版。

## 制作

1. 运行 `python run.py new projects/<项目名>`。助手填写 `brief.md`、`script.txt`、`cover.json`、`visuals.json`，并记录来源。稿件先展示具体问题，再解释原理和实例，结尾回扣。写成自然可朗读的中文。
2. 自行复改事实、逻辑、重复和读音，运行 `python run.py review projects/<项目名>`。规则检查仅提供线索，结合上下文修改。
3. 运行 `python run.py voice projects/<项目名>`。默认一次合成全稿，再进行声学对齐和节奏处理。检查转写覆盖、时间戳、时长和音频峰值。长稿超过模型能力时说明限制，按章节显式分段处理。详见 [声音规范](references/audio.md)。
4. 按稿件填写各章节的标题和节点，准备相关原创插画或授权素材。需要实机操作时使用当前可用浏览器工具录制并检查真实结果。工具能力见 [工具说明](references/tools.md)。
5. 运行 `python run.py prepare projects/<项目名> <集号>` 和 `python run.py render <集号> --test`。默认接入原版 Three.js 片头片尾，并生成当期封面。样片通过后可去掉 `--test` 正式渲染。单独导出封面使用 `python run.py cover <集号> --layout both`。
6. 检查实际编码视频的开场、正文、片尾、字幕、安全区、封面和声音。发现问题在新目录修订并保留已交付文件。按 [验收规范](references/quality-iteration.md) 交付路径及限制。

## 边界

参考音、模型、凭据和成片留在本机。上传素材或调用收费服务前遵循用户授权和连接器提示。默认包含人声和片头片尾机械音效。实机录屏、配乐和主题插画按任务使用已授权素材或可用工具。剪映草稿须核实连接器能否创建并重开，工作台可交付视频和字幕。
