# 工具与工作台

在技能的 `workbench/` 目录运行命令。安装和参考音配置见 [安装说明](../README.md)，工程细节见 [工作台说明](../workbench/README.md)。

## 制作入口

```powershell
py -3.12 doctor.py
py -3.12 run.py new projects/episode-new
# 填写稿件、封面、章节画面和来源记录
py -3.12 run.py review projects/episode-new
py -3.12 run.py voice projects/episode-new
py -3.12 run.py prepare projects/episode-new episode-new
py -3.12 run.py render episode-new --test
py -3.12 run.py cover episode-new --layout both --test
```

Linux 将 `py -3.12` 换成 `python3.12`。正式渲染可去掉 `--test`。使用 `render <集号> --picture` 导出正文净画面，使用 `--no-bookends` 跳过片头片尾。

## 选择工具

| 任务 | 工具 | 注意事项 |
| --- | --- | --- |
| 正文和封面 | Remotion | 章节与字幕按实际语音时间轴生成。 |
| 片头片尾 | Three.js、Playwright | 修改场景后用 `render_bookend.py` 生成新缓存。 |
| 语音和字幕 | Qwen3-TTS、Whisper | 先运行诊断。参考音保存在本机。 |
| 实机录制 | 可用的浏览器或录屏工具 | 核对真实操作及结果，需登录时按工具提示处理。 |
| 主题插画 | 图像生成工具或授权素材 | 将图片放入项目并填写封面 `art`。 |
| 配乐与音效 | Sound 或授权音轨 | 按任务单独混音并保留来源。缓存片头片尾含合成机械音效。 |
| 剪辑 | 剪映连接器或本地编辑器 | 原生草稿需验证能重开和单独改轨。 |
| 验收 | FFmpeg、视频预览 | 检查实际编码、画面、音频和字幕。 |

竖屏默认使用跨平台安全区。可通过 `prepare --help` 查看平台选项。使用 `studio/safe_zone_preview.py` 叠加预览，发布前在平台实机复核。

剪映首次提交任务前按连接器要求告知数据传递和积分消耗。仅在用户授权范围内提交，检查实际任务状态和输出。
