# 潮序 TIDE · 知识视频制作 Skill

从一个主题出发，让 Codex 完成资料核对、口播编写、声音制作、实机演示、动效、封面与成片验收。面向中文知识短视频，默认沿用潮序 TIDE 的白底品牌视觉。

**适合谁用**　需要持续制作科技科普视频、希望复用品牌规范和制作流程的创作者。

**交付什么**　按任务生成完整视频、封面和项目文件。需要后期修改时，可另外整理净画面、人声、字幕及剪辑清单。

> 本仓库提供制作规范、参考文档和工作区检查脚本。模型权重、个人参考音、品牌素材、视频工程及剪映账号需要在制作环境中单独配置。

## 潮序片头片尾与 LOGO 示例

以下图片取自 Three.js 原版片头片尾，展示磁带、播放键、品牌底图、主题封面和片尾互动。图中封面为示例占位内容。示例图不含音频。

### 片头分镜

![潮序 TIDE 片头分镜](examples/tide-bookends/intro-storyboard.png)

[播放键细节](examples/tide-bookends/intro-detail.png)

### 片尾分镜

![潮序 TIDE 片尾分镜](examples/tide-bookends/outro-storyboard.png)

[互动按键细节](examples/tide-bookends/outro-detail.png)

### 品牌字标

![潮序 TIDE 字标示例](examples/tide-bookends/logo-guide.png)

透明 PNG [深色](examples/tide-bookends/tide-logo.png) · [反白](examples/tide-bookends/tide-logo-dark.png)

矢量 SVG [深色](examples/tide-bookends/tide-logo.svg) · [反白](examples/tide-bookends/tide-logo-dark.svg)

## 快速开始

### 1. 安装技能

需要支持自定义技能的 Codex、Git，以及对本私有仓库的访问权限。在 PowerShell 中执行以下命令。若目标目录已存在，先检查其来源和改动，避免覆盖。

```powershell
New-Item -ItemType Directory -Force "$HOME/.codex/skills" | Out-Null
git clone https://github.com/Larisea/tide-video-production.git "$HOME/.codex/skills/tide-video-production"
```

刷新 Codex 的技能列表或重启客户端，确认能发现 `tide-video-production`。已通过 Git 克隆的安装可用 `git -C "$HOME/.codex/skills/tide-video-production" pull --ff-only` 更新。若使用 `CODEX_HOME`，请将安装路径换成其 `skills` 子目录。

### 2. 准备制作工作区

在包含 `studio/produce.py` 的潮序工作区运行检查。以下以 Windows 的 `E:\AI-BoKe` 为例，按实际路径调整。

```powershell
Set-Location E:\AI-BoKe
$skill = "$HOME/.codex/skills/tide-video-production"
python "$skill/scripts/check_workspace.py" --root .
```

检查脚本列出常用入口是否存在，不验证模型、插件或账号是否可用。使用本地 Qwen 环境时继续运行

```powershell
$py = 'tools/qwen-tts/.venv/Scripts/python.exe'
& $py studio/produce.py doctor
```

若缺少环境，先按工作区现有安装说明配置依赖。不同工作区可采用其他已授权工具，具体见 [工具与命令](references/tools.md)。

### 3. 在 Codex 中发起制作

可以直接输入

> 使用 `$tide-video-production`，制作一期介绍 HyperFrames 的中文知识短视频。先展示成品效果和经过核实的项目数据，再用真实操作解释它解决的问题。沿用潮序白底模板，交付成片和竖屏封面。

也可以给出已有项目目录，要求修改配音、字幕、演示或封面。助手应保留已交付版本，并在新版本中修复问题。

## 制作流程

| 阶段 | 制作内容 | 可检查的结果 |
| --- | --- | --- |
| 选题与查证 | 明确观众、核心问题、结论，核对原始资料和数据日期 | 选题说明、来源记录 |
| 口播编辑 | 先呈现结果，再解释问题、原理和实操；自行复改 | 可直接朗读的 `script.txt` |
| 声音 | 使用已授权参考音合成连续旁白，校对读音、停顿和峰值 | 旁白、对齐时间戳、处理记录 |
| 画面 | 录制真实操作，结合 Remotion 或 HyperFrames 动效；必要时用 Blender | 录屏、镜头与时间轴 |
| 合成 | 对齐字幕、配乐、音效和品牌片头片尾 | 成片、封面及所需分轨 |
| 验收 | 检查实际编码文件、读音、字幕、安全区和封面缩略图 | 可播放的交付文件、新版修订记录 |

开头尽早展示可验证的结果。演示要解释操作前后的变化。字幕位于下方并检查平台控件遮挡，封面标题和主题主图按每期内容填写。详细设计规则见 [编导与画面](references/editorial-visual.md)。

## 工具与依赖

| 工具 | 用途 | 配置说明 |
| --- | --- | --- |
| Codex | 执行技能、协调制作和验收 | 必需，需能发现本技能 |
| Python、FFmpeg / ffprobe | 制作入口、音视频处理和检查 | 使用本地制作流程时配置 |
| Qwen3-TTS、Whisper | 本地配音与语音对齐 | 使用本地配音流程时配置，参考音仅存本地 |
| Node.js、Remotion / HyperFrames | 时间轴动效与渲染 | 按所选工程安装依赖 |
| ego-browser | 真实网页演示与录制 | 按需启用并核对页面权限 |
| Blender | 有解释价值的空间镜头 | 可选 |
| 图像生成、Sound | 主题插画、原创声音 | 按需使用可用插件或已授权素材 |
| 剪映 MCP | 剪辑任务与工程协作 | 按需启用，提交可能消耗积分 |

插件和技能以当前会话实际可用能力为准。本仓库不会自动安装模型或开通服务。剪映任务可能传输素材及必要的账号设备信息，提交前遵循连接器提示和用户授权。个人参考音、凭据和模型不应提交到本仓库。

## 本地制作命令

竖屏排版按 [平台安全区配置](references/safe-zones.json) 选择工作区。默认使用跨平台保守版，单平台可在 `prepare` 时添加 `--platform douyin` 等参数。发布前在实际应用中复核控件遮挡，详细规则见 [编导与画面](references/editorial-visual.md)。

以下命令适用于已配置的潮序工作区。项目目录和集数标识应使用尚未占用的名称。创建项目后，由助手填写稿件、画面和封面配置，再继续制作。

```powershell
$py = 'tools/qwen-tts/.venv/Scripts/python.exe'
$p = 'studio/examples/episode-demo'
& $py studio/produce.py new $p
# 填写 script.txt、visuals.json、cover.json 和来源记录
& $py studio/produce.py review $p
& $py studio/produce.py voice $p
& $py studio/produce.py prepare $p episode-demo
& $py studio/produce.py render episode-demo --test
& $py studio/produce.py cover episode-demo --layout both --test
```

样片通过后，去掉对应命令的 `--test` 正式导出。查看 `python studio/produce.py --help` 获取当前参数。声音修订可用 `refine-voice <源项目> <新目录>` 保留旧版。完整参数与净画面导出见 [工具与命令](references/tools.md)。

## 仓库结构

```text
tide-video-production/
├── SKILL.md                       # Codex 技能入口
├── agents/openai.yaml             # 技能界面信息
├── references/
│   ├── editorial-visual.md        # 编导、视觉与封面
│   ├── audio.md                   # 配音、配乐与混音
│   ├── tools.md                   # 工具选择与命令
│   └── quality-iteration.md       # 验收与迭代
└── scripts/check_workspace.py     # 只读工作区入口检查
```

## 常见问题

- **Codex 找不到技能**　检查安装目录中是否直接包含 `SKILL.md`，刷新技能列表，并确认当前客户端使用的 Codex 用户目录。
- **检查显示入口存在，制作仍失败**　运行 `produce.py doctor`，检查实际 Python 环境、模型和 Node 依赖。入口存在不代表运行正常。
- **配音机械或英文读错**　检查稿件读音、语气指导和实际转写。优先调整完整稿件的表达并重新合成，保留原音轨。
- **字幕被遮挡或片尾声音突兀**　检查实际导出画面与平台控件，试听片尾并追溯音效源。处理方法见 [声音规范](references/audio.md) 和 [验收规范](references/quality-iteration.md)。
- **只有剪辑素材，没有剪映草稿**　先确认 MCP 是否支持创建与打开原生工程。交付可导入素材时，应明确其状态。

## 维护与迭代

1. 根据真实反馈修正对应的参考文件、脚本或工作区实现。单期内容和私人素材保留在该期项目。
2. 更新 `SKILL.md` 中的版本，检查文档链接并运行工作区检查。
3. 检查 Git 差异，确认没有凭据、个人参考音、模型或成片。同步前核对远程分支，保留他人提交，避免强制推送。

## 参考

仓库说明结构参考 [Anthropic Skills](https://github.com/anthropics/skills) 的安装与示例组织方式，以及 [OpenAI Skills](https://github.com/openai/skills) 的技能入口说明。技能格式另见 [Agent Skills 标准](https://agentskills.io/)。
