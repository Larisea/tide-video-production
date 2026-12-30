# 潮序 TIDE 知识视频制作

安装此 Skill 后，仓库内的 `workbench/` 提供可运行的本地制作工程。助手负责选题、核对资料、撰稿和复改，再调用工程生成配音、字幕、封面与视频。默认输出竖屏，使用潮序白底视觉及原版 Three.js 片头片尾。

## 先看示例

### 片头

![片头分镜](examples/tide-bookends/intro-storyboard.png)

[播放键细节](examples/tide-bookends/intro-detail.png)

### 片尾

![片尾分镜](examples/tide-bookends/outro-storyboard.png)

[互动按键细节](examples/tide-bookends/outro-detail.png)

### 品牌字标

![字标示例](examples/tide-bookends/logo-guide.png)

透明 PNG [深色](examples/tide-bookends/tide-logo.png) · [反白](examples/tide-bookends/tide-logo-dark.png)

矢量 SVG [深色](examples/tide-bookends/tide-logo.svg) · [反白](examples/tide-bookends/tide-logo-dark.svg)

## 安装

需要有权访问此私有仓库的 GitHub 账号、支持自定义技能的 Codex、Git、64 位 Python 3.12、Node.js 和 npm。默认本地配音需要 NVIDIA CUDA 显卡及兼容的 PyTorch 环境。首次安装会联网下载依赖、浏览器和模型，模型可能占用数 GB 磁盘空间。

Windows PowerShell 中运行

```powershell
New-Item -ItemType Directory -Force "$HOME/.codex/skills" | Out-Null
git clone https://github.com/Larisea/tide-video-production.git "$HOME/.codex/skills/tide-video-production"
Set-Location "$HOME/.codex/skills/tide-video-production/workbench"
py -3.12 bootstrap.py --models
```

如使用自定义 `CODEX_HOME`，将安装路径换为其 `skills` 子目录。Linux 使用 `python3.12 bootstrap.py --models`。需要根据显卡驱动选择 PyTorch 官方 CUDA 安装源时，可通过 `--torch-index-url` 传入 [PyTorch 安装页](https://pytorch.org/get-started/locally/) 给出的索引地址。安装脚本会创建独立虚拟环境、安装 Node 依赖并下载 Playwright Chromium。模型下载可延后，之后用虚拟环境运行 `download_models.py`。

## 配置参考音

准备本人或已获得授权的清晰单人语音，以及与录音一致的 UTF-8 逐字稿。参考音保存在本机，不会随仓库发布。以下命令中的文件路径按实际位置替换。

```powershell
$py = "./tools/qwen-tts/.venv/Scripts/python.exe"
& $py configure_voice.py --audio "D:/voice/reference.wav" --transcript-file "D:/voice/reference.txt" --authorized
py -3.12 doctor.py
py -3.12 run.py smoke
```

Linux 的虚拟环境解释器为 `tools/qwen-tts/.venv/bin/python`。诊断全部通过后，样片写入 `studio/renders/`，稿件和声音保存在 `projects/`。如果诊断失败，按输出检查 CUDA、模型、参考音和浏览器。显存不足时先关闭其他 GPU 程序。模型下载需自行确认网络访问和模型许可。

## 开始制作

刷新 Codex 技能列表，输入

> 使用 `$tide-video-production`，制作一期介绍注意力机制的中文知识短视频，交付竖屏成片和封面。

助手会在 `workbench/projects/` 创建新项目，填写稿件、封面和章节画面配置。手动执行时可以参考

```powershell
py -3.12 run.py new projects/my-episode
# 填写 projects/my-episode 内的 script.txt、cover.json、visuals.json
py -3.12 run.py review projects/my-episode
py -3.12 run.py voice projects/my-episode
py -3.12 run.py prepare projects/my-episode my-episode
py -3.12 run.py render my-episode --test
py -3.12 run.py cover my-episode --layout both --test
```

去掉 `--test` 可正式渲染。默认片头 6 秒、片尾 8 秒，正文按配音时间轴生成。使用 `render <集号> --no-bookends` 可导出正文，`--picture` 可导出正文净画面。已有输出不会覆盖，请使用新集号。片头片尾场景可在 `studio/templates/tide-bookends/` 修改，重渲染说明见 [工作台说明](workbench/README.md)。

## 包含的内容

- `SKILL.md` 和 `references/` 提供编导、声音、平台安全区和验收规范。
- `workbench/studio/` 包含稿件、配音、对齐、节奏处理和合成入口。
- `workbench/pilot/` 包含 Remotion 正文、封面和品牌排版工程。
- `workbench/branding/` 与 Three.js 场景包含品牌素材及无个人语音的缓存片头片尾。
- `workbench/` 内提供安装、诊断、参考音配置和样片命令。

实机录屏、主题插画和背景音乐需按任务使用已授权素材或当前可用工具。当前默认成片包含人声与片头片尾音效。剪映原生草稿需要单独核实连接器能力，工作台提供视频和字幕素材。

## 更新与隐私

已克隆的安装可用 `git pull --ff-only` 更新。更新前备份本地改动。参考音、模型、虚拟环境、项目和输出都被 Git 忽略。不要将凭据或个人录音提交到仓库。字体许可位于 `workbench/licenses/`。
