#!/usr/bin/env python3
"""Check data/learn/<lang>.json before pushing a new Q&A article.
Usage: python3 tools/learn_check.py [site_dir] [--since yyyy-mm-dd]  -> exit 0 if OK.
Schema/slug/related checks run on every article; word and length checks only on articles
published on or after --since (default: today, GMT+7), so older approved pages are left alone.
Used by the daily article schedules (approved 07/12/2026)."""
import datetime as dt, json, os, re, sys

args = sys.argv[1:]
since = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=7)).date().isoformat()
if '--since' in args:
    i = args.index('--since'); since = args[i + 1]; del args[i:i + 2]
root = args[0] if args else os.path.join(os.path.dirname(__file__), '..')
LANGS = ['en', 'ar', 'vi', 'zh-hant']
EXAMPLES = {'plan', 'news', 'zone', 'context', 'session', 'invalidation', 'track', 'scenarios'}
SLUG = re.compile(r'[a-z0-9]+(?:-[a-z0-9]+){0,8}')
# method words, rule codes, signals and promises never go on the public site
BAN = re.compile(
    r'\bEMA\s?\d*|\bDow\b|\bOB\b|order ?blocks?|\bFVG\b|fair value gap|\bRSI\b|#\s?\d|\bS[1-9]\b|\b[A-C][1-9]\.\d'
    r'|guaranteed (?:profit|return)|đảm bảo lãi|chắc chắn thắng|ربح مضمون|أرباح مضمونة|保證獲利|穩賺'
    r'|<|>|javascript:|https?://|www\.|@[a-z0-9_]{3,}|gmail|token|password|-100\d{6,}', re.I)
CAPS = re.compile(r'\b(?:BUY|SELL)\b')          # no shouted calls in articles
MIN = {'en': 1300, 'ar': 1000, 'vi': 1300, 'zh-hant': 450}
errs = []


def texts(o, key=''):
    if isinstance(o, dict):
        for k, v in o.items(): yield from texts(v, k)
    elif isinstance(o, list):
        for v in o: yield from texts(v, key)
    elif isinstance(o, str) and key not in ('slug', 'publish', 'related', 'example', 'old_slugs', 'cta'):
        yield o


for lang in LANGS:
    p = os.path.join(root, 'data', 'learn', f'{lang}.json')
    if not os.path.exists(p): continue
    try: items = json.load(open(p, encoding='utf-8'))
    except Exception as e:
        errs.append(f'{lang}: JSON lỗi – {e}'); continue
    slugs = [x.get('slug', '') for x in items]
    for s in {s for s in slugs if slugs.count(s) > 1}: errs.append(f'{lang}: slug trùng {s}')
    for x in items:
        w = f'{lang}/{x.get("slug")}'
        if not SLUG.fullmatch(x.get('slug', '')): errs.append(f'{w}: slug sai dạng')
        if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', str(x.get('publish', ''))): errs.append(f'{w}: publish phải yyyy-mm-dd')
        for k in ('q', 'title', 'answer'):
            if not (isinstance(x.get(k), str) and x[k].strip()): errs.append(f'{w}: thiếu {k}')
        if x.get('example') not in EXAMPLES: errs.append(f'{w}: example phải là một trong {sorted(EXAMPLES)}')
        if not isinstance(x.get('order'), int): errs.append(f'{w}: order phải là số nguyên')
        secs = x.get('sections') or []
        if len(secs) < 2: errs.append(f'{w}: cần ít nhất 2 mục sections')
        for s in secs:
            if not (isinstance(s, dict) and s.get('h') and any(k in s for k in ('p', 'ul', 'ol'))): errs.append(f'{w}: section cần h + p|ul|ol')
        if len(x.get('faq') or []) < 2: errs.append(f'{w}: cần ít nhất 2 câu faq')
        for r in x.get('related') or []:
            if r not in slugs: errs.append(f'{w}: related "{r}" không có trong {lang}.json')
        if str(x.get('publish', '')) < since: continue
        for t in texts(x):
            m = BAN.search(t) or CAPS.search(t)
            if m: errs.append(f'{w}: chữ cấm "{m.group(0)}" trong "{t[:60]}…"')
        n = sum(len(t) for t in texts(x))
        if n < MIN[lang]: errs.append(f'{w}: bài quá ngắn ({n} ký tự)')

if errs:
    print('\n'.join(errs)); sys.exit(1)
print('learn OK')
