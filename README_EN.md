# guide-learning

[中文](README.md) · [English](README_EN.md) · [MIT](LICENSE) · [Tests](https://github.com/AYUawa2008/guide-learning/actions/workflows/test.yml)

A Codex tutoring skill that remembers where a lesson stopped. Start with a study plan, ask follow-up questions at any depth, and return to the exact step you paused. The skill tracks explanations, understanding, practice and mastery separately.

![Local dashboard with a sample linear regression lesson](examples/dashboard.png)

Download [the interactive demo](examples/demo.html) and open it locally. The demo uses fictional course data. The bundled interface and teaching instructions are in Chinese.

## Install

Requires Codex, Git and Python 3.9+ with SQLite JSON support. No third-party Python packages are required. Check for an existing installation before cloning.

### Windows · PowerShell

```powershell
$root = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { "$HOME/.codex" }
git clone https://github.com/AYUawa2008/guide-learning.git "$root/skills/guide-learning"
```

### macOS / Linux

```sh
git clone https://github.com/AYUawa2008/guide-learning.git "${CODEX_HOME:-$HOME/.codex}/skills/guide-learning"
```

Start a new Codex conversation. Restart Codex if the skill has not appeared yet.

> $guide-learning I want to study machine learning. Ask about my background before planning a course. Teach me in English.

## During a lesson

- Say “Where does this formula come from?” to save the current step and open a side question. Nested questions unwind in reverse order.
- Say “Back to the main lesson” to return and keep unresolved questions on record.
- Say “Stop for today” to save the lesson. “Continue” resumes at the saved step. Daily records use UTC+8.
- Say “Show my progress” for a fresh map. Inline interaction requires visualize support, with Mermaid as a fallback. Previous messages retain their original snapshots.
- Say “Open the local dashboard” for a separate page that checks for updates about every two seconds while visible.

## Storage and tests

The journal, dashboard and backups live under `~/.guide-learning` by default. Set `GUIDE_LEARNING_HOME` to use another directory. Keep these files private. A requested inline map includes course data in the conversation.

Run `python scripts/learn.py backup` from the repository to back up all courses. See the [command reference in Chinese](references/progress_schema.md) for per-course exports and imports.

Run `python -m unittest discover -s tests -v` to test with isolated temporary data.

[Changelog](CHANGELOG.md) · [MIT license](LICENSE)
