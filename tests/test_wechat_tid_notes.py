import importlib.util
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
spec = importlib.util.spec_from_file_location('tid_fixed_converter', ROOT / 'docx_to_wechat.py')
converter = importlib.util.module_from_spec(spec)
spec.loader.exec_module(converter)


class ThreadNoteTests(unittest.TestCase):
    def report(self, hot_url, detail_url, hot_title='榜单标题', detail_title='正文改写标题', note='真实的逐帖点评。'):
        return f'''# 飞客日报 📋 2026-12-01
## 🔥 热门讨论
1. **{hot_title}**（34回/26390阅）[农业银行] {hot_url}
## 疑问求助
### 农业银行 摘要
- 🔗 {detail_title} {detail_url}
- 📊 34回 / 26390阅
- 💬 点评：{note}
'''

    def test_protocol_query_and_title_changes(self):
        daily = converter.parse_daily(self.report(
            'https://www.flyert.com.cn/forum.php?mod=viewthread&tid=123&extra=page%3D1',
            'http://www.flyert.com.cn/forum.php?tid=123&mod=viewthread'))
        posts = [p for s in daily['sections'] for p in s['posts']]
        self.assertEqual(len(posts), 1)
        self.assertEqual(posts[0]['note'], '真实的逐帖点评。')

    def test_identical_url_does_not_match_self(self):
        url = 'https://www.flyert.com.cn/forum.php?tid=123'
        daily = converter.parse_daily(self.report(url, url))
        self.assertEqual(daily['sections'][0]['posts'][0]['note'], '真实的逐帖点评。')

    def test_same_title_different_tid_does_not_borrow(self):
        daily = converter.parse_daily(self.report(
            'https://www.flyert.com.cn/forum.php?tid=123',
            'https://www.flyert.com.cn/forum.php?tid=456', '相同标题', '相同标题'))
        post = daily['sections'][0]['posts'][0]
        self.assertFalse(post['note'])
        output = converter._post_card(post, True)
        self.assertIn('暂无可核实点评', output)
        self.assertNotIn('以结果分享为主', output)

    def test_five_notes_survive_and_total_stays_16(self):
        # Self-contained fixture: no dated local reports required in a checkout.
        ranked = [
            f"{i}. **榜单标题{i}**（34回/26390阅）[农业银行] "
            f"https://www.flyert.com.cn/forum.php?mod=viewthread&tid={i}&extra=page%3D1"
            for i in range(1, 6)
        ]
        details = [
            f"### 农业银行 摘要{i}\n"
            f"- 🔗 正文改写标题{i} http://www.flyert.com.cn/forum.php?tid={i}&mod=viewthread\n"
            f"- 📊 34回 / 26390阅\n"
            f"- 💬 点评：第{i}个帖子独有的真实点评。"
            for i in range(1, 17)
        ]
        source = "\n".join([
            "# 飞客日报 📋 2026-12-01", "## 🔥 热门讨论",
            *ranked, "## 疑问求助", *details,
        ])
        daily = converter.parse_daily(source)
        hot = next(s for s in daily['sections'] if s['name'] == '热门讨论')
        self.assertEqual(len(hot['posts']), 5)
        notes = [p['note'] for p in hot['posts']]
        self.assertTrue(all(notes))
        self.assertEqual(len(set(notes)), 5)
        self.assertEqual(sum(len(s['posts']) for s in daily['sections']), 16)
        output = converter.build_body(daily, True)
        self.assertNotIn('以结果分享为主', output)
        self.assertNotIn('先核对活动规则、门槛和领奖期限', output)


if __name__ == '__main__':
    unittest.main()
