#!/usr/bin/env python3
"""Tell Bing (and other IndexNow engines: Yandex, Seznam, Naver) that pages changed, so they recrawl now.
Usage: python3 tools/indexnow.py URL [URL ...]   (only https://nexuscore.trade/ URLs; up to 10,000)
The key file /f186b582d3b5f8dc6b1cd8361843c29d.txt at the site root proves we own the domain (public by design).
Google does not use IndexNow; for Google, request indexing in Search Console. Added 07/12/2026."""
import json, sys, urllib.request

KEY = 'f186b582d3b5f8dc6b1cd8361843c29d'
urls = [u for u in sys.argv[1:] if u.startswith('https://nexuscore.trade/')]
if not urls: sys.exit(__doc__)
body = json.dumps({'host': 'nexuscore.trade', 'key': KEY, 'keyLocation': f'https://nexuscore.trade/{KEY}.txt', 'urlList': urls}).encode()
req = urllib.request.Request('https://api.indexnow.org/indexnow', data=body, headers={'Content-Type': 'application/json; charset=utf-8'})
try:
    with urllib.request.urlopen(req, timeout=30) as r: print('IndexNow', r.status, len(urls), 'URL')
except urllib.error.HTTPError as e:
    print('IndexNow lỗi', e.code, e.read()[:200]); sys.exit(1)
