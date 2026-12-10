"""Run after deployment; tests the real website, API, CORS and Table Storage."""
import json
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, HTTPRedirectHandler, build_opener


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


opener = build_opener(NoRedirect())
website, api = sys.argv[1:3]
origin = website.rstrip('/')


def call(url, method='GET', data=None, headers=None):
    req = Request(url, method=method, data=data, headers=headers or {})
    try:
        with opener.open(req, timeout=60) as res:
            return res.status, res.headers, res.read()
    except HTTPError as exc:
        return exc.code, exc.headers, exc.read()


for attempt in range(18):
    try:
        status, _, _ = call(api + '/health')
        if status == 200:
            break
    except (URLError, TimeoutError):
        pass
    time.sleep(10)
else:
    raise SystemExit('Function health endpoint did not become ready.')

status, _, page = call(website)
assert status == 200 and b'ShortLink' in page and api.encode() in page
status, headers, _ = call(api + '/links', 'OPTIONS', headers={
    'Origin': origin, 'Access-Control-Request-Method': 'POST',
    'Access-Control-Request-Headers': 'content-type',
})
assert status in (200, 204), status
assert headers.get('Access-Control-Allow-Origin') == origin, dict(headers)
headers = {'Content-Type': 'application/json', 'Origin': origin}
target = 'https://example.com/?source=shortlink-smoke'
status, response_headers, body = call(api + '/links', 'POST', json.dumps({'url': target}).encode(), headers)
assert status == 201, (status, body)
assert response_headers.get('Access-Control-Allow-Origin') == origin
link = json.loads(body)
code = link['code']
assert link['visits'] == 0
status, headers, _ = call(api + '/r/' + code)
assert status == 302 and headers.get('Location') == target
status, _, body = call(api + '/links/' + code)
assert status == 200 and json.loads(body)['visits'] == 1
status, _, _ = call(api + '/links/not-valid')
assert status == 404
status, _, _ = call(api + '/links', 'POST', b'{"url":"javascript:alert(1)"}', {'Content-Type':'application/json'})
assert status == 400
print('Live smoke test passed: website, CORS, creation, redirect, persisted count, error handling.')
