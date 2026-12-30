# 本地档案协议

Python 3.9+ 标准库。以下命令均在技能根目录执行，或把脚本替换成绝对路径。PowerShell 7 可用单引号包裹 JSON。大对象用 UTF-8 临时文件，把参数写成 '@绝对路径'。使用明确课程编号，点号代表最近活动课。中文环境可先设 $env:PYTHONUTF8='1'。

```powershell
python scripts/learn.py list
python scripts/learn.py create demo '{"name":"课程名","goal":"最终可完成的任务","background":"起点和前置","nodes":[{"id":"A1","stage":"阶段名","chapter":"章名","title":"主题","why":"为何学习","deps":[]},{"id":"A2","stage":"阶段名","chapter":"章名","title":"应用","why":"与目标的联系","deps":["A1"],"optional":true}]}'
python scripts/learn.py use demo
python scripts/learn.py status demo
python scripts/learn.py plan demo
python scripts/learn.py record demo 1 '[{"op":"checkpoint","point":"例一的第二步","note":"第一步的结论"},{"op":"ask","kind":"前置","title":"所需概念"}]'
python scripts/learn.py map demo global
python scripts/learn.py map demo chapter A1
python scripts/learn.py map demo day
python scripts/learn.py html demo 'course-demo.html'
```

示例仅说明格式，不运行示例建档。课程编号使用小写字母、数字、下划线、短横线。按教学顺序列出节点，稳定编号以大写字母开头，后接字母数字或下划线，Q 加数字保留给插问。deps 仅指向更早的真实依赖，无依赖写 []。主线必需的前置应列为必修。相同阶段和章名归组，避免交错。可在 plan 添加 source 等资料。起点默认首个必修节点。

record 后跟课程编号、刚读到的 revision 和单个事件对象或按序事件数组。每批全成功才提交。冲突时重读核对，不盲重试。create、use、import 和 record 会激活课程。focus 是实际续讲位置，current 是主线节点，last.at 是上一事件的作用对象，弹栈后以 focus 和 last.point 为准。status 返回当前节点、最近断点、栈、待解决项、下一未完必修节点、各项最新证据和今日记录。plan 查看详细路线。history 编号 [YYYY-MM-DD] 查看原始事件（含历次证据）。status 编号 [YYYY-MM-DD] 仅过滤 daily、previous，其余为当前状态。

| op | 其他字段与作用 |
|---|---|
| checkpoint | point 精确下一步，note 本轮核心内容。作用于栈顶或主线 |
| pause / end / resume | 可带 point、note，默认保留断点。resume 解除暂停 |
| ask | title 问题，kind 可选 插问、前置、推导、拓展。resume 写被打断的步骤，省略则沿用 point |
| resolve / defer | note 结论或遗留疑点。弹出一层并恢复原步骤，多层可批处理 |
| reopen | id 如 Q1，在原父位置重新进入暂存问题 |
| taught / skip | note 核心内容或跳过依据。只标当前主线，停留等待继续 |
| understood / practiced / independent / mastered | note 证据，可带 id 指定主线节点，互不推定 |
| move | id 下一节点。按序且前置已讲或已跳过，用户明确指定跳转、复习或选修才提供 reason 记录原意 |
| revise | reason 用户要求，plan 完整新路线。先 backup，退出分支后保留旧编号和标题，可将不再必修项转为可选，历史仍可查 |

map 的 chapter 可省略节点编号，day 可追加北京时间日期。将返回内容放进 mermaid 代码围栏。

## 对话内图谱协议

仅在本轮明确请求查看学习进度或图谱时执行。常规保存和下课无需生成对话图。

使用当前会话支持的 visualize 技能，按其规则读取 SKILL.md。定位本线程 workspace_roots 中的 visualizations 目录，不硬编码旧会话路径。运行以下只读命令，用实际课程名和线程目录替换参数。

```powershell
python -B scripts/learn.py inline demo '本线程可视化目录的绝对路径' chapter
```

最后一个参数可选 global、chapter、day，后面还可追加 YYYY-MM-DD。三种视图可在图内切换。day 显示当日事件序列，顶部续讲位置取当前档案。命令返回 path、revision、focus。与最新状态核对，有并发更新时重新读档再生成。将返回的 path 代入 visualize 要求的内容引用，在本轮最终回复单独一行展示，禁止只发路径、外链或源码。保持教学正文和必要复盘，避免重复解释图中信息。

每个结果独立保存，只反映生成时已提交的记录。本轮若同时有教学事件，先写入再按请求生成一次。生成失败不可重复提交进度。若没有 visualize 能力则直接 map 同范围并内嵌 Mermaid。独立页的自动同步与对话图分开，通常不发独立页链接。

## 自动同步的本地知识图谱

运行 `python scripts/learn.py dashboard` 重建并返回固定入口 ~/.guide-learning/dashboard/index.html。可直接用浏览器打开并收藏，不需要启动服务。create、record（含 end）、use、import 提交后自动更新对应课程文件和目录。结果中 dashboard 为入口，dashboard_error 表示课程已保存但发布失败，先重建，不要重发事件。升级模板后重开页面以加载新版界面。

前台页面约每 2 秒检查本地目录版本，重新切到前台也会检查。默认跟随活动课，手动切到其他课程后查看该课，重新加载恢复跟随。左栏切换章节或按加减号展开和收起。图上可拖节点、平移、缩放，节点加减号控制插问分支。定位当前会打开对应章节和隐藏分支。视图调整仅作用于当前页面，不改变档案。图谱与相邻的本地 JS 数据文件要放在一起，包含全部课程私人记录，不要分享整个目录。若浏览器禁止本地脚本可尝试 Edge。

html 命令另存独立单课离线快照，路径选择用户可访问的位置，每次用新文件名。快照包含笔记且不会自动同步，勿擅自分享。

数据在 ~/.guide-learning/courses.sqlite3，按课程追加事件，时间为 UTC+8。GUIDE_LEARNING_HOME 可重定向整个数据目录，测试时使用临时目录。升级只换技能文件。使用以下命令迁移，文件均不覆盖，导入需要新课程编号。

```powershell
python scripts/learn.py export demo '路径.json'
python scripts/learn.py backup
python scripts/learn.py import new_id '@路径.json' demo
```

backup 生成全部课程的带时间戳 JSON 文件并返回路径。按原编号逐课恢复，单课文件可省略最后的原编号。最后 use 选定活动课。
