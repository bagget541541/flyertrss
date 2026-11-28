import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import docx_to_wechat as renderer
import llm_daily_gen as daily


class InvalidThreadPipelineTests(unittest.TestCase):
    def test_generation_omits_excluded_threads_and_keeps_valid_body(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            links = [{"tid": str(i), "title": f"帖子{i}",
                      "url": f"https://www.flyert.com.cn/forum.php?tid={i}"} for i in (1, 2)]
            (root / "links_0101.json").write_text(json.dumps(links), encoding="utf-8")
            (root / "threads_detail_0101.json").write_text(json.dumps([
                {"tid": "1", "content": "", "excluded": True},
                {"tid": "2", "content": "有效正文"},
            ]), encoding="utf-8")
            argv = ["llm_daily_gen.py", str(root / "links_0101.json"),
                    "--out-dir", str(root), "--dry-run"]
            with patch.object(sys, "argv", argv), patch.object(daily, "load_tid_category", return_value={}), \
                    patch.object(daily, "build_prompt", return_value="test prompt") as prompt, \
                    contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(daily.main(), 0)
            self.assertEqual([row["tid"] for row in prompt.call_args.args[0]], ["2"])

    def test_both_html_modes_omit_source_and_retain_counts(self):
        data = renderer.parse_daily(
            "# 飞客日报 2026-11-28\n\n"
            "> 共 2 条讨论 | 数据源：flyert.com.cn 信用卡版块\n\n"
            "## 其他\n\n### 其他 有效帖子\n"
            "- 🔗 有效帖子：https://www.flyert.com.cn/forum.php?tid=2\n"
            "- 📊 3回 / 3000阅\n- 💬 点评：此项活动需要按银行规则参与。\n")
        for paste_mode in (False, True):
            body = renderer.build_body(data, paste_mode)
            self.assertNotIn("数据源", body)
            self.assertIn("共 1 条讨论", body)


if __name__ == "__main__":
    unittest.main()
