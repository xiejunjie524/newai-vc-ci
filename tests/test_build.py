import unittest
from datetime import datetime, timezone

from scripts import build
from scripts.news_sources import categorize, safe_url, merge_articles


class NewsTests(unittest.TestCase):
    def test_topic_boundaries(self):
        examples = {'特斯拉自动驾驶模型发布': 'automotive', '新款 iPhone 影像芯片': 'digital', 'DDR5 内存送样': 'hardware', '量子卫星通信新进展': 'technology', 'OpenAI 升级密码体系': 'industry'}
        for title, category in examples.items():
            self.assertEqual(categorize(title, 'technology'), category)

    def test_unsafe_urls_and_markup(self):
        self.assertEqual(safe_url('javascript:alert(1)'), '')
        self.assertEqual(safe_url('http://127.0.0.1/'), '')
        self.assertNotIn('<script>', build.esc('<script>alert(1)</script>'))

    def test_source_time_and_slug_are_preserved(self):
        old = dict(url='https://example.com/item', title='An article', slug='stable', first_seen='2026-12-01T00:00:00+00:00', published_at='2026-11-30T00:00:00+00:00', kind='media')
        incoming = dict(old, slug='changed', first_seen='2026-12-08T00:00:00+00:00')
        result = merge_articles([incoming], [old])[0]
        self.assertEqual(result['slug'], 'stable')
        self.assertEqual(result['first_seen'], old['first_seen'])

    def test_feature_selection_does_not_duplicate_stories(self):
        items = [dict(slug=str(i), title=f'Story {i}', category=category, lang='zh', image='/test.webp', summary='Summary') for i, category in enumerate(['digital','digital','automotive','research','hardware'])]
        selected = build.choose_features(items)
        self.assertEqual(len({row['slug'] for row in selected}), 4)
        self.assertEqual(len({row['category'] for row in selected}), 4)


if __name__ == '__main__':
    unittest.main()
