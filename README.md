# guide-learning

[中文](README.md) · [English](README_EN.md) · [MIT](LICENSE) · [Tests](https://github.com/AYUawa2008/guide-learning/actions/workflows/test.yml)

一个能记住上次讲到哪一步的 Codex 教学技能。它先了解你的基础和目标，再规划路线。中途可以追问、换课或下课，回来时从保存的步骤继续。

![线性回归示例课的本地知识图谱](examples/dashboard.png)

下载 [交互示例](examples/demo.html) 后用浏览器打开，试试缩放、拖拽、折叠插问和切换章节。示例数据为虚构课程。

## 安装

需要 Codex、Git 和 Python 3.9+（含 SQLite JSON 支持）。无需安装第三方 Python 包。已有同名目录时先检查本地修改，避免覆盖。

### Windows · PowerShell

```powershell
$root = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { "$HOME/.codex" }
git clone https://github.com/AYUawa2008/guide-learning.git "$root/skills/guide-learning"
```

### macOS / Linux

```sh
git clone https://github.com/AYUawa2008/guide-learning.git "${CODEX_HOME:-$HOME/.codex}/skills/guide-learning"
```

在新的 Codex 对话中输入以下内容。如果技能列表尚未更新，重启 Codex。

> $guide-learning 我想系统学习人工智能，请先了解我的基础，再帮我规划路线。

## 插问后，怎么回到原来的步骤？

```mermaid
flowchart TD
    A["梯度下降 · 参数更新"] -.-> B["插问 · 偏导数"]
    B -.-> C["追问 · 为什么固定截距？"]
    C -. 返回 .-> B
    B -. 返回 .-> A
    A --> D["下一节 · 学习率"]
    style A fill:#dbeafe,stroke:#2563eb,color:#1e40af
    style B fill:#fef3c7,stroke:#d97706,color:#78350f
    style C fill:#fef3c7,stroke:#d97706,color:#78350f
```

每次插问保存父级断点。说“回到主线”可以逐层返回，尚未解决的问题会留下记录。讲过、理解、实际练习、独立完成与熟练掌握分别记录。

| 你可以说 | 结果 |
| --- | --- |
| 继续上次的课 | 从当前课程的断点恢复 |
| 等等，这个公式是怎么来的？ | 保存当前步骤，临时讲解推导 |
| 今天到这里 | 记录当天内容与下次起点，日期按北京时间划分 |
| 显示学习进度 | 按需生成最新章节交互图 |
| 看看全局路线 / 今天的学习进度 | 查看全局或当日路线 |
| 打开独立导航页 | 提供可持续刷新的本地入口 |

平时静默保存。对话里的图谱只在请求时生成，历史消息保留当时的进度。交互图需要当前客户端支持 visualize，不支持时使用 Mermaid。独立导航页在前台约每两秒检查一次本地更新，不需要启动服务器。

## 数据与备份

- 默认目录为 `~/.guide-learning`，可通过 `GUIDE_LEARNING_HOME` 更改。升级技能时保留该目录。
- 本地数据库、备份和导航页包含私人学习内容。不要将它们提交到公共仓库。请求内嵌图时，课程数据会进入对话。
- 在仓库目录运行 `python scripts/learn.py backup` 备份全部课程。更多命令见[档案协议](references/progress_schema.md)。
- 运行 `python -m unittest discover -s tests -v` 执行测试。测试使用独立临时目录。

[版本记录](CHANGELOG.md) · [MIT 许可证](LICENSE)
