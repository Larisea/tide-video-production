# 本地制作工作台

本目录可独立于原作者工作区运行。默认流程使用 Python、Remotion、Three.js 和本地 Qwen3-TTS。所有路径相对本目录解析。安装步骤见 [技能说明](../README.md)。

## 环境与诊断

使用 Python 3.12、Node.js 和 npm。默认配音链路需要 NVIDIA CUDA 显卡及与驱动匹配的 PyTorch。macOS 和纯 CPU 配音尚未接入。安装时执行 `python bootstrap.py --models`。需要自行选择 CUDA wheel 时，传入 `--torch-index-url`，索引地址以 [PyTorch 官方安装页](https://pytorch.org/get-started/locally/) 为准。模型较大，下载可能耗时。

安装脚本会自动解包随附字体并校验完整性。

配置参考音后执行 `python doctor.py`。检查包含 Python 包导入、CUDA、模型缓存、浏览器、品牌资源和渲染入口。全部通过后执行 `python run.py smoke`，完成真实配音、字幕、封面和片头片尾的样片渲染。诊断通过仍需检查样片的画面和音频。

如果已拥有兼容的 Python 环境，可设置 `TIDE_PYTHON` 为解释器绝对路径。模型缓存可通过 `TIDE_MODEL_HOME` 指定。默认模型为 Qwen3-TTS 1.7B Base 和 Whisper large-v3-turbo。下载及使用遵循对应模型许可。

官方 Base 克隆接口使用参考音控制音色。此版本不向 Base 模型传入自定义语气指令，节奏由后处理调整。需要明显不同的表达时，可重新配置有授权的参考音。

## 项目文件

每期用 `python run.py new projects/<名称>` 创建目录。填写 `brief.md`、`script.txt`、`cover.json` 和 `visuals.json`。在 `brief.md` 中记录观众、核心问题、结论、来源及核对日期。

稿件每行一句，用 `[章节名]` 分组，`*关键词*` 标记重音。可以用 `{读法=>字幕写法}` 分开读音和字幕。章节名与 `visuals.json` 的键一致。示例

```json
{
  "开场": {"title": "从录音到字幕", "nodes": ["口播", "录音", "时间轴"]}
}
```

`cover.json` 的 `titleA`、`titleB`、`deck` 必须填写。主题图可放到项目内，并用相对路径填写 `art`。留空使用品牌潮汐图。支持 `white`、`light`、`dark`、`alert`，默认白底。

## 输出

依次运行 `review`、`voice`、`prepare`、`render`。配音生成 `vo/narration.wav`、`words.json`、时间轴与节奏处理记录。模型对齐失败时检查稿件读音和参考音，保留失败产物供排查，并使用新项目目录重试。长稿受模型单次生成长度限制，可在项目的 `voice-split-section.txt` 中写入第二段开始的章节名。

`prepare` 接受 `--platform universal|douyin|xiaohongshu` 等安全区选项，以 `python run.py prepare --help` 为准。成片在 `studio/renders/`，字幕和中间配置在 `pilot/public/episodes/<集号>/`。默认渲染包含片头 6 秒、片尾 8 秒。封面支持横竖两种画幅。正文默认竖屏。

## 修改片头片尾

Three.js 场景位于 `studio/templates/tide-bookends/intro/scene.html` 和 `outro/scene.html`。品牌底图在 `branding/tide/`。默认使用随附的缓存成片，片头最后两秒会按当期封面重新渲染。

使用虚拟环境解释器重建缓存，先输出到新文件

```powershell
& ./tools/qwen-tts/.venv/Scripts/python.exe render_bookend.py intro portrait --output projects/new-intro.mp4
& ./tools/qwen-tts/.venv/Scripts/python.exe render_bookend.py outro portrait --output projects/new-outro.mp4
```

可用 `landscape` 输出横屏，片头可用 `--cover` 指定封面。确认新片后备份原缓存，再将对应文件放到 `studio/templates/tide-bookends/renders/intro-portrait.mp4` 或 `outro-portrait.mp4`。重建使用合成机械音效，修改时序后应同步调整 `render_bookend.py` 中的音效时间。

## 维护与隐私

本工作台不包含个人参考音、模型权重或账号凭据。项目及本地模型目录已加入 Git 忽略规则。字体使用 SIL Open Font License，许可文本在 `licenses/`。播放浏览器需要本机允许访问回环地址。浏览器可执行文件可用 `CHROME_PATH` 指定。FFmpeg 默认由 Python 的 imageio-ffmpeg 提供。
