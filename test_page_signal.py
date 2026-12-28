import unittest
from page_signal import inspect, audit

URL = 'https://example.org/'
BODY = '<title>Sample</title><h1>Welcome</h1>' + 'Word ' * 30


class TestPage(unittest.TestCase):
    def test_root_slash(self):
        html = BODY + '<link rel="canonical" href="https://EXAMPLE.org">'
        self.assertEqual(inspect(html, URL)['result'], 'clear')

    def test_path_slash(self):
        html = BODY + '<link rel="canonical" href="/care/">'
        self.assertIn('other_canonical', inspect(html, URL + 'care')['review'])

    def test_conflict(self):
        html = BODY + '<link rel=canonical href="/a"><link rel=canonical href="/b">'
        self.assertIn('conflicting_canonicals', inspect(html, URL)['review'])

    def test_meta(self):
        for name, rule in [('robots', 'none'), ('Googlebot', 'NOINDEX, follow')]:
            tag = f'<meta name="{name}" content="{rule}">'
            self.assertEqual(inspect(tag, URL)['result'], 'noindex')

    def test_header(self):
        self.assertEqual(inspect(BODY, URL, ['googlebot: noindex'])['result'], 'noindex')
        self.assertEqual(inspect(BODY, URL, ['otherbot: noindex'])['result'], 'clear')

    def test_template(self):
        html = '<template><h1>Hidden</h1></template><a href="/iletisim">İletişim</a>'
        result = inspect(html, URL)
        self.assertTrue(result['link_hints']['contact'])
        self.assertIn('missing_h1', result['review'])

    def test_invalid_input(self):
        self.assertEqual(audit('file:///example')['result'], 'unknown')

    def test_challenge(self):
        self.assertEqual(inspect('<title>Just a moment...</title>', URL)['result'], 'unknown')
