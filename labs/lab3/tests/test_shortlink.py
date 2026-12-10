import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'app'))
from shortlink import (  # noqa: E402
    DuplicateCode, InvalidURL, LinkNotFound, StorageBusy,
    create_link, follow_link, get_link, new_code, validate_url,
)


class MemoryStore:
    def __init__(self):
        self.links = {}

    def create(self, code, url):
        if code in self.links:
            raise DuplicateCode()
        self.links[code] = {'code': code, 'url': url, 'visits': 0}

    def get(self, code):
        if code not in self.links:
            raise LinkNotFound()
        return self.links[code].copy()

    def increment(self, code):
        target = self.get(code)['url']
        self.links[code]['visits'] += 1
        return target


class ShortLinkTests(unittest.TestCase):
    def setUp(self):
        self.store = MemoryStore()
        self.target = 'https://www.technikum-wien.at/?demo=1#lab'

    def test_create_lookup_and_follow(self):
        result = create_link(self.store, self.target)
        self.assertRegex(result['code'], r'^[A-Za-z0-9]{8}$')
        self.assertEqual(result['visits'], 0)
        self.assertEqual(get_link(self.store, result['code']), result)
        for _ in range(3):
            self.assertEqual(follow_link(self.store, result['code']), self.target)
        self.assertEqual(get_link(self.store, result['code'])['visits'], 3)

    def test_short_url_used_by_qr_counts_as_normal_visit(self):
        from urllib.parse import urlsplit
        result = create_link(self.store, self.target)
        short_url = 'https://func.example.com/api/r/' + result['code']
        code = urlsplit(short_url).path.rsplit('/', 1)[-1]
        self.assertEqual(get_link(self.store, code)['visits'], 0)
        self.assertEqual(follow_link(self.store, code), self.target)
        self.assertEqual(get_link(self.store, code)['visits'], 1)
        self.assertEqual(get_link(self.store, code)['visits'], 1)

    def test_collision_retried_without_overwriting(self):
        create_link(self.store, self.target, lambda: 'AAAAAAAA')
        codes = iter(['AAAAAAAA', 'BBBBBBBB'])
        result = create_link(self.store, 'https://example.com/', lambda: next(codes))
        self.assertEqual(result['code'], 'BBBBBBBB')
        self.assertEqual(get_link(self.store, 'AAAAAAAA')['url'], self.target)

    def test_collision_limit(self):
        create_link(self.store, self.target, lambda: 'AAAAAAAA')
        with self.assertRaises(StorageBusy):
            create_link(self.store, self.target, lambda: 'AAAAAAAA')

    def test_missing_and_malformed_code(self):
        for code in ('zzzzzzzz', '../secret', '', None):
            with self.subTest(code=code), self.assertRaises(LinkNotFound):
                follow_link(self.store, code)

    def test_invalid_urls(self):
        for value in (None, {}, '', 'example.com', 'javascript:alert(1)',
                      'ftp://example.com', 'https://', 'https://user:pass@example.com',
                      'https://example.com\r\nX-Test: injected', 'https://example.com:99999',
                      'https://example.com\\evil.test', 'https://%65xample.com',
                      'https://example.com/' + 'a' * 2048):
            with self.subTest(value=value), self.assertRaises(InvalidURL):
                create_link(self.store, value)
        self.assertEqual(len(self.store.links), 0)

    def test_valid_urls(self):
        for url in (self.target, 'http://example.org/', 'https://example.com:443/a%20b'):
            with self.subTest(url=url):
                self.assertEqual(validate_url(url), url)

    def test_generated_codes(self):
        for _ in range(30):
            self.assertRegex(new_code(), r'^[A-Za-z0-9]{8}$')


if __name__ == '__main__':
    unittest.main()
