"""Optional browser integration tests for the self-contained ShortLink frontend.

Run with: python -m pip install playwright opencv-python numpy
          python -m playwright install chromium
          python -m unittest discover -s labs/lab3/tests -v
The existing CI needs no additional dependencies; browser tests are skipped
with an explicit reason when optional test tools are absent.
"""
import json
import tempfile
import unittest
from pathlib import Path

try:
    import cv2
    import numpy as np
    from playwright.sync_api import sync_playwright
except ImportError:
    cv2 = np = sync_playwright = None

API = 'https://func-sl-test.example.com/api'
CODE = 'aB12cd34'
TARGET = 'https://example.com/long/path?demo=1'
SHORT = API + '/r/' + CODE
HTML = Path(__file__).resolve().parents[1] / 'web' / 'index.html'


@unittest.skipUnless(sync_playwright and cv2 is not None, 'Install optional Playwright and OpenCV test dependencies.')
class QRBrowserTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.playwright = sync_playwright().start()
        try:
            cls.browser = cls.playwright.chromium.launch()
        except Exception:
            cls.playwright.stop()
            raise

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.playwright.stop()

    def setUp(self):
        self.context = self.browser.new_context(accept_downloads=True)
        self.addCleanup(self.context.close)
        self.page = self.context.new_page()
        self.visits = 0

        def api(route):
            req = route.request
            headers = {'access-control-allow-origin': '*',
                       'access-control-allow-methods': 'GET, POST, OPTIONS',
                       'access-control-allow-headers': 'content-type'}
            if req.method == 'OPTIONS':
                route.fulfill(status=204, headers=headers)
                return
            if req.url == SHORT:
                self.visits += 1
                route.fulfill(status=302, headers={**headers, 'location': TARGET})
                return
            if req.url == API + '/links' and req.method == 'POST':
                assert req.post_data_json['url'] == TARGET
                status = 201
            elif req.url == API + '/links/' + CODE:
                status = 200
            else:
                route.fulfill(status=404, headers=headers, json={'error': 'Not found'})
                return
            route.fulfill(status=status, headers=headers,
                          json={'code': CODE, 'url': TARGET, 'visits': self.visits})

        self.context.route(API + '/**', api)
        self.context.route(TARGET, lambda r: r.fulfill(body='Destination'))
        self.context.route('https://shortlink.test/', lambda r: r.fulfill(
            content_type='text/html', body=HTML.read_text(encoding='utf-8').replace(
                '__SHORTLINK_API_BASE__', API)))
        self.page.goto('https://shortlink.test/')

    def create(self):
        self.page.locator('#url').fill(TARGET)
        self.page.locator('#create-button').click()
        self.page.locator('#qr-canvas').wait_for(state='visible')
        self.assertEqual(self.page.locator('#short-url').get_attribute('href'), SHORT)

    def decode(self, raw):
        self.assertTrue(raw.startswith(b'\x89PNG\r\n\x1a\n'))
        pixels = cv2.imdecode(np.frombuffer(raw, dtype=np.uint8), cv2.IMREAD_GRAYSCALE)
        self.assertIsNotNone(pixels)
        self.assertEqual(pixels.shape[0], pixels.shape[1])
        self.assertGreaterEqual(pixels.shape[0], 400)
        value, _, _ = cv2.QRCodeDetector().detectAndDecode(pixels)
        self.assertEqual(value, SHORT)
        return value

    def test_png_download_and_qr_redirect(self):
        self.create()
        with self.page.expect_download() as download:
            self.page.locator('#download').click()
        file = download.value
        self.assertEqual(file.suggested_filename, 'shortlink-' + CODE + '.png')
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'qr.png'
            file.save_as(path)
            url = self.decode(path.read_bytes())
        tab = self.context.new_page()
        tab.goto(url)
        self.assertEqual(tab.url, TARGET)
        self.page.locator('#refresh').click()
        self.page.wait_for_function("document.getElementById('visits').textContent === '1'")

    def test_lookup_and_theme(self):
        self.page.locator('#lookup').fill(SHORT)
        self.page.locator('#lookup-button').click()
        self.page.locator('#qr-canvas').wait_for(state='visible')
        self.assertEqual(self.page.locator('#short-url').get_attribute('href'), SHORT)
        initial = self.page.locator('html').get_attribute('data-theme')
        self.page.locator('#theme').click()
        selected = self.page.locator('html').get_attribute('data-theme')
        self.assertNotEqual(initial, selected)
        self.page.reload()
        self.assertEqual(self.page.locator('html').get_attribute('data-theme'), selected)

    def test_responsive_layout(self):
        self.create()
        for width in (320, 390, 768, 1440):
            with self.subTest(width=width):
                self.page.set_viewport_size({'width': width, 'height': 900})
                self.assertTrue(self.page.evaluate(
                    'document.documentElement.scrollWidth <= window.innerWidth'))
                self.assertTrue(self.page.locator('#download').is_visible())
                self.assertTrue(self.page.locator('#refresh').is_visible())


if __name__ == '__main__':
    unittest.main()
