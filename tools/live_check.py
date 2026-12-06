#!/usr/bin/env python3
"""Check that pages are really live on nexuscore.trade (not just pushed).
Usage: python3 tools/live_check.py URL [URL ...] [--text "words that must be on the page"] [--wait 600]
Polls every 30 s until every URL answers 200 (and contains --text, if given) or --wait seconds pass.
Exit 0 = all live, 1 = something still missing (prints which). Lesson from 07/12/2026: a run can say
"published" while nothing reached the site, so the daily article schedules call this after each push."""
import sys, time, urllib.request

args, text, wait = [], None, 600
a = sys.argv[1:]
while a:
    x = a.pop(0)
    if x == '--text': text = a.pop(0)
    elif x == '--wait': wait = int(a.pop(0))
    else: args.append(x)
if not args: sys.exit(__doc__)


def ok(url):
    try:
        req = urllib.request.Request(url + ('&' if '?' in url else '?') + f'lc={int(time.time())}', headers={'User-Agent': 'nexus-live-check'})
        with urllib.request.urlopen(req, timeout=20) as r:
            body = r.read().decode('utf-8', 'replace')
            return r.status == 200 and (text is None or text in body)
    except Exception:
        return False


end = time.time() + wait
left = list(args)
while True:
    left = [u for u in left if not ok(u)]
    if not left: print('LIVE:', ' '.join(args)); sys.exit(0)
    if time.time() >= end: break
    time.sleep(30)
print('CHƯA LÊN sau', wait, 'giây:', ' '.join(left)); sys.exit(1)
