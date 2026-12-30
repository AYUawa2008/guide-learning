import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
PLAN = dict(name="示例", goal="实践", background="入门", nodes=[
    dict(id="A1", stage="基础", chapter="第一章", title="概念", why="了解", deps=[]),
    dict(id="A2", stage="应用", chapter="第二章", title="应用", why="实践", deps=["A1"]),
])


class LearningTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.home = Path(work.name)
        self.cli("create", "a", PLAN)

    def cli(self, *args, fail=False):
        params = [json.dumps(a) if isinstance(a, (list, dict)) else str(a) for a in args]
        proc = subprocess.run(
            [sys.executable, "-B", str(ROOT / "scripts" / "learn.py"), *params],
            cwd=self.home, capture_output=True, encoding="utf-8",
            env=dict(os.environ, GUIDE_LEARNING_HOME=str(self.home), PYTHONUTF8="1"))
        if fail:
            self.assertNotEqual(proc.returncode, 0)
            return
        self.assertEqual(proc.returncode, 0, proc.stderr)
        try:
            return json.loads(proc.stdout)
        except json.JSONDecodeError:
            return proc.stdout.strip()

    def test_nested_return_across_sessions(self):
        self.cli("record", "a", 1, [
            dict(op="checkpoint", point="主线下一步"),
            dict(op="ask", title="第一问"),
            dict(op="checkpoint", point="补充第二步"),
            dict(op="ask", title="第二问"), dict(op="end")])
        self.cli("create", "b", PLAN)
        self.assertEqual(self.cli("status", ".")["course"], "b")
        self.assertEqual(self.cli("use", "a")["focus"], "Q2")
        first = self.cli("record", "a", 6, dict(op="defer", note="下次再看"))
        self.assertEqual(first["last"]["point"], "补充第二步")
        second = self.cli("record", "a", 7, dict(op="resolve", note="已解决"))
        self.assertEqual(second["last"]["point"], "主线下一步")
        self.assertEqual(list(second["unresolved"]), ["Q2"])
        self.assertEqual(second["focus"], "A1")

    def test_invalid_batch_rolls_back_and_stale_writes_fail(self):
        self.cli("record", "a", 1, [dict(op="ask", title="问题"),
                 dict(op="move", id="A2")], fail=True)
        self.assertEqual(self.cli("status", "a")["revision"], 1)
        result = self.cli("record", "a", 1, dict(op="taught", note="已讲"))
        self.assertEqual(list(result["marks"]["A1"]), ["taught"])
        self.cli("record", "a", 1, dict(op="end"), fail=True)
        self.assertEqual(self.cli("status", "a")["revision"], 2)

    def test_snapshot_and_dashboard(self):
        before = self.cli("inline", "a", self.home)
        result = self.cli("record", "a", 1, dict(op="end", point="</script><script>"))
        after = self.cli("inline", "a", self.home, "day")
        self.assertEqual((before["revision"], after["revision"]), (1, 2))
        self.assertNotEqual(before["path"], after["path"])
        self.assertTrue(Path(result["dashboard"]).is_file())
        bundle = self.home / "dashboard" / "course-a.js"
        self.assertIn('"version": 2', bundle.read_text(encoding="utf-8"))
        html = self.cli("html", "a", self.home / "snapshot.html")
        for path in (after["path"], html):
            self.assertNotIn("</script><script>", Path(path).read_text(encoding="utf-8"))
        self.assertIn("flowchart TD", self.cli("map", "a", "global"))
        self.assertEqual(self.cli("status", "a")["revision"], 2)

    def test_export_and_backup(self):
        path = self.cli("export", "a", self.home / "one.json")
        self.cli("import", "a", "@" + path, fail=True)
        self.cli("import", "b", "@" + path)
        self.cli("import", "copy", "@" + self.cli("backup"), "b")
        self.assertEqual(self.cli("history", "copy"), self.cli("history", "a"))
