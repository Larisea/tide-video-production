# 潮序视频制作技能

这是潮序 TIDE 知识视频制作的 Codex 技能包。入口为 `SKILL.md`，详细流程在 `references/`，工作区检测脚本在 `scripts/`。

## 使用

将此目录放在 Codex 可发现的 skills 目录下，例如 Windows 的 `%USERPROFILE%\.codex\skills\tide-video-production`。也可在项目的 AGENTS.md 中引用本目录的 `SKILL.md`。重新启动或刷新客户端后，在技能列表确认发现结果。

技能指导制作流程。模型、品牌素材、Remotion 工程和剪映服务需要在实际工作区另行配置。运行 `python scripts/check_workspace.py --root <工作区>` 可检查常用本地入口。缺少可选工具时按任务选择替代方法。

## 维护

在工作区根据真实制作反馈更新技能、参考文件和相关脚本。更新 `SKILL.md` 中的版本号，运行工作区检查，并验证 Markdown 链接和技能格式。提交前检查差异，确认没有凭据、个人参考音、模型或成片。

使用 Git 保留版本历史。推送前检查远程分支和他人提交，发生分歧时先合并或提出分支，避免强制推送。
