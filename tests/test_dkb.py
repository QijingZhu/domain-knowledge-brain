import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DKB = ROOT / "skills" / "dkb-shared" / "scripts" / "dkb.py"

DAY0 = "2026-01-01"
DAY_CLEAN = "2026-01-01"
DAY_STALE = "2026-06-01"

BODY = (
    "## 结论\n导出前先判空，空文件直接返回。\n\n"
    "## 边界\n非空文件不适用。\n\n"
    "## 核心节\n- 见 app/export.py:12\n\n"
    "## 检查点\n- 阶段：编码实施\n- 动作：先判空再写\n- 判据：空文件导出返回错误码 0\n"
)


def run(*args):
    return subprocess.run([sys.executable, str(DKB), *args], capture_output=True, text=True)


class DkbTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.kb = str(Path(self.tmp.name) / "kb")

    def tearDown(self):
        self.tmp.cleanup()

    def new(self, typ="requirement", title="导出功能的验收标准要可解析", triggers="导出,JSON", today=DAY0):
        return run("new", "--kb", self.kb, "--type", typ, "--title", title,
                   "--triggers", triggers, "--today", today)

    def card_path(self, cid="KB-0001"):
        return next(Path(self.kb).glob(f"cards/*/{cid}.md"))

    def inject(self, cid="KB-0001", by="楚歌", today=DAY0):
        return run("state", "--kb", self.kb, "--id", cid, "--to", "injected", "--by", by, "--today", today)

    def fill_body(self, cid="KB-0001"):
        p = self.card_path(cid)
        text = p.read_text(encoding="utf-8")
        end = text.find("\n---", 4)
        p.write_text(text[: end + 4] + "\n" + BODY, encoding="utf-8")

    def test_new_creates_candidate_and_check_passes(self):
        r = self.new()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("新建候选卡 KB-0001", r.stdout)
        self.assertTrue(self.card_path().exists())
        self.assertIn("status: candidate", self.card_path().read_text(encoding="utf-8"))
        r = run("check", "--kb", self.kb)
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("模板占位文字", r.stdout)
        self.fill_body()
        r = run("check", "--kb", self.kb)
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("PASS KB-0001", r.stdout)
        self.assertIn("全部合规", r.stdout)

    def test_ids_increment(self):
        self.new()
        r = self.new(title="第二张卡")
        self.assertIn("KB-0002", r.stdout)

    def test_missing_section_rejected(self):
        self.new()
        p = self.card_path()
        p.write_text(p.read_text(encoding="utf-8").replace("## 边界", "## 别的"), encoding="utf-8")
        r = run("check", "--kb", self.kb)
        self.assertEqual(r.returncode, 1)
        self.assertIn("缺章节「## 边界」", r.stdout)

    def test_too_long_rejected(self):
        self.new()
        p = self.card_path()
        p.write_text(p.read_text(encoding="utf-8") + "\n".join(f"- 多余 {i}" for i in range(12)) + "\n",
                     encoding="utf-8")
        r = run("check", "--kb", self.kb)
        self.assertEqual(r.returncode, 1)
        self.assertIn("超过上限 20 行", r.stdout)

    def test_checkpoint_must_be_three_lines(self):
        self.new()
        p = self.card_path()
        text = p.read_text(encoding="utf-8")
        p.write_text(text.replace("- 判据：每条验收标准都能用命令或肉眼核对\n", ""), encoding="utf-8")
        r = run("check", "--kb", self.kb)
        self.assertEqual(r.returncode, 1)
        self.assertIn("正好三行", r.stdout)
        self.assertIn("缺「判据」", r.stdout)

    def test_state_flow(self):
        self.new()
        r = run("state", "--kb", self.kb, "--id", "KB-0001", "--to", "injected")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("人工闸门", r.stderr)

        r = self.inject()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("candidate → injected", r.stdout)

        r = run("state", "--kb", self.kb, "--id", "KB-0001", "--to", "effective")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("一次只能走一步", r.stderr)

        r = run("state", "--kb", self.kb, "--id", "KB-0001", "--to", "used")
        self.assertEqual(r.returncode, 0, r.stderr)
        r = run("state", "--kb", self.kb, "--id", "KB-0001", "--to", "effective")
        self.assertEqual(r.returncode, 0, r.stderr)
        r = run("state", "--kb", self.kb, "--id", "KB-0001", "--to", "used")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("只能往前走", r.stderr)

    def test_search_only_injected(self):
        self.new(title="导出功能的验收标准要可解析", triggers="导出,JSON")
        self.new(title="导出大文件要分页", triggers="导出")
        self.inject("KB-0001")
        r = run("search", "--kb", self.kb, "--query", "导出 JSON")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("命中 1 张", r.stdout)
        self.assertIn("KB-0001 | 导出功能的验收标准要可解析", r.stdout)
        self.assertNotIn("KB-0002", r.stdout)

    def test_search_top_limit(self):
        self.new(title="导出 A", triggers="导出")
        self.new(title="导出 B", triggers="导出")
        self.inject("KB-0001")
        self.inject("KB-0002")
        r = run("search", "--kb", self.kb, "--query", "导出", "--top", "1")
        self.assertIn("命中 1 张", r.stdout)
        self.assertNotIn("KB-0002", r.stdout)

    def test_hit_counted(self):
        self.new()
        r = run("hit", "--kb", self.kb, "--id", "KB-0001", "--today", DAY0)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("命中 +1（共 1 次", r.stdout)
        text = self.card_path().read_text(encoding="utf-8")
        self.assertIn("hits: 1", text)
        self.assertIn(f"last_hit: {DAY0}", text)

    def test_quickref_only_lists_active(self):
        self.new(title="导出功能的验收标准要可解析", triggers="导出,JSON")
        self.new(title="还没审的卡", triggers="导出")
        self.inject("KB-0001")
        r = run("quickref", "--kb", self.kb)
        self.assertEqual(r.returncode, 0, r.stdout)
        text = (Path(self.kb) / "QUICKREF.md").read_text(encoding="utf-8")
        self.assertIn("| KB-0001 | 导出功能的验收标准要可解析 | 导出,JSON |", text)
        self.assertNotIn("KB-0002", text)

    def test_audit_reports_cold_and_stale(self):
        self.new()
        self.inject()
        r = run("audit", "--kb", self.kb, "--today", DAY_STALE)
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("冷卡", r.stdout)
        self.assertIn("KB-0001", r.stdout)
        self.assertIn("过期", r.stdout)

    def test_audit_clean(self):
        self.new()
        self.fill_body()
        self.inject()
        run("hit", "--kb", self.kb, "--id", "KB-0001", "--today", DAY_CLEAN)
        r = run("audit", "--kb", self.kb, "--today", DAY_CLEAN)
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("0 项告警", r.stdout)

    def test_audit_quota_per_type(self):
        for i in range(9):
            self.new(title=f"同类卡 {i}", triggers="x")
        r = run("audit", "--kb", self.kb, "--today", DAY0)
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("超了", r.stdout)

    def test_top_must_be_positive(self):
        r = run("search", "--kb", self.kb, "--query", "x", "--top", "0")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("--top", r.stderr)


if __name__ == "__main__":
    unittest.main()
