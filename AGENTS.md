# YC Agile Agent Skills 维护规则

本仓库是 MyAgents skills 的公开精选副本；`route-work` 归本仓库所有。技能帮助 Agent 在复杂任务中定位、决策、试验、规划、协作和验证；小而明确的任务应直接完成。

## 使用与边界

1. 技能可由用户通过 `$skill-name` 明确调用，也可由支持技能路由的运行时按任务匹配使用。
2. 在用户给定的任务范围内，可逆的试验、规划和实现直接衔接推进；改变方向、对外发布或需要取舍时才等用户决定。
3. 不绑定具体模型、子代理名称或桌面端工具字段；以运行时实际提供的能力为准。
4. 保持技能短小、可读、可独立使用。

## 同步与维护

- 除 `route-work` 外，skill 正文改动先进 MyAgents，再同步到这里；不在本仓库分叉正文，不从运行时目录反向导入。
- 同步：从 MyAgents 一个已提交的 HEAD 取文；删掉 frontmatter 的 `targets`／`install_mode`；`pi-agy-*` 改名为 `agy-*`；对 MyAgents 独有 skill、私有路径、机器名、主机名和公司名称的引用改写为通用说法或删除；提交前逐行检查 diff 有无泄露。
- 在两份 README 的更新记录写明取自的 MyAgents 提交；MyAgents 已退役的 skill 在这里一并移除。
- `skills/` 中每个目录是一个可安装的 skill，入口为 `SKILL.md`。新增、移除 skill 或改变其适用范围时，同步更新两份 README 的分类与来源列、`THIRD_PARTY_NOTICES.md`，以及 `skills/route-work/SKILL.md` 的路线与易混对照。
- `README.md`（中文）与 `README.en.md`（英文）内容保持一致。改编的 skill 在 `THIRD_PARTY_NOTICES.md` 记录上游版本；采纳上游更新时审阅后合并并更新版本行。
- Astra 等模型的适配状态和个人配置经验写在 README，技能正文保持模型无关；区分初步使用经验和系统评测结论。
- 介绍 Ponytail 或 Stop That Shit 时，提醒从各自上游安装完整插件及其 hooks，不以某一个独立 skill 代替。
- 不提交公司内部代码、数据、系统名称细节或配置，也不提交私有路径、凭据、缓存或运行时导出物。
- 改动后运行 `python -m pytest tests -q`。
