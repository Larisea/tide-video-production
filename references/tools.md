# 工具与本地工作区

## 平台安全区

安全区配置见 [safe-zones.json](safe-zones.json)。本地 `prepare` 默认使用 `universal`，可附加 `--platform douyin` 等选择平台。使用 `python studio/safe_zone_preview.py --image <抽帧.png> --platform douyin --output <预览.png>` 检查模拟界面。`--guides` 显示工作区边框。

## 选择工具

| 任务 | 优先使用 | 注意事项 |
| --- | --- | --- |
| 讲解动效 | Remotion 或 HyperFrames | Remotion 使用项目的 React 时间轴和现有模板。HyperFrames 使用实际工程预览与逐帧输出。根据已有项目选择。 |
| 语音与字幕 | 本地 Qwen3-TTS、Whisper、studio | 先运行 doctor 检查环境。参考音留在本机。按实测音频更新时间轴。 |
| 实机录制 | ego-browser 或用户已授权的浏览器 | 先查看页面状态，记录真实操作，保留原录屏。需登录时按工具提示交接。 |
| 空间建模 | Blender | 仅当空间关系或剖面本身有解释价值时使用。输出可替换的镜头。 |
| 主题插画 | imagegen 或已有授权素材 | 需要时使用图像技能和生成工具。保留主题图来源。 |
| 配乐与声音 | Sound 或现有授权音轨 | 按用户要求选择。已有合适配乐时直接编辑混音。 |
| 剪辑 | 剪映 MCP | 检查 hub、editor 的实际能力。原生草稿需验证能重开和单独改轨。 |
| 验收 | FFmpeg、ffprobe、可用的视频理解工具 | 检查编码信息、抽帧、音频电平和真实观看效果。 |

插件和技能以当前会话可用列表为准。Remotion 可按需读取 remotion-create、remotion-render、remotion-captions、remotion-elements。浏览器操作按 ego-browser 技能执行。缺少插件时先核实本地能力，明确区分素材导出和已创建的剪辑草稿。

剪映首次提交任务前按连接器要求原样告知数据传递和积分消耗。提交可能消耗积分；SVIP 不等于免费调用。仅在用户授权范围内提交，检查实际任务状态和输出。

## 本地命令

在 `E:\\AI-BoKe` 根目录运行，路径可替换。以下为现有工作区入口，运行前核对实际版本。

```powershell
$py = 'tools/qwen-tts/.venv/Scripts/python.exe'
$p = 'studio/examples/episode-new'
& $py studio/produce.py doctor
& $py studio/produce.py new $p
# 助手填写 script.txt、visuals.json、cover.json 及必要的来源文件
& $py studio/produce.py review $p
& $py studio/produce.py voice $p
& $py studio/produce.py prepare $p episode-new
& $py studio/produce.py render episode-new --test
# 样片通过后去掉 --test 正式渲染
& $py studio/produce.py cover episode-new --layout both --test
```

`pilot/` 包含 Remotion 工程，`studio/hyperframes-lab/` 包含 HyperFrames 依赖。需要净画面时使用 `render <slug> --picture`，并按实际导出能力整理字幕和分轨。已有配音修订可使用 `refine-voice <源目录> <新目录>`。实际参数以 `--help` 为准。
