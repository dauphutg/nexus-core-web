#!/usr/bin/env python3
"""Validate data/latest.json, data/history.json, data/signals.json before pushing.
Usage: python3 tools/check.py [site_dir]   -> exit 0 if OK, prints problems otherwise."""
import json, re, sys, os

root = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), '..')
errs = []
SIDES = {'SELL', 'BUY'}
BIAS = {'SELL', 'BUY', 'TWO_WAY', 'STAND_ASIDE'}

def bi(o, where):
    if not (isinstance(o, dict) and isinstance(o.get('vi'), str) and isinstance(o.get('en'), str) and o['vi'].strip() and o['en'].strip()):
        errs.append(f'{where}: cần {{"vi": "...", "en": "..."}} đủ 2 thứ tiếng')
        return
    if where.startswith('chart'): return
    if not (isinstance(o.get('ar'), str) and o['ar'].strip()):
        errs.append(f'{where}: thiếu bản tiếng Ả Rập "ar"')
    # Traditional Chinese (/zh-hant/, from 12/11/2026): required in latest.json, optional elsewhere
    if 'zh' in o and not (isinstance(o['zh'], str) and o['zh'].strip()):
        errs.append(f'{where}: "zh" rỗng')
    if not where.startswith('moves/') and not (isinstance(o.get('zh'), str) and o['zh'].strip()):
        errs.append(f'{where}: thiếu bản tiếng Hoa phồn thể "zh"')

def num(x, where):
    if not isinstance(x, (int, float)) or not (1000 < x < 20000):
        errs.append(f'{where}: giá không hợp lệ ({x!r})')

def load(name):
    try:
        with open(os.path.join(root, 'data', name), encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        errs.append(f'{name}: không đọc được JSON – {e}')
        return None

p = load('latest.json')
if p:
    if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', str(p.get('date', ''))): errs.append('date phải dạng yyyy-mm-dd')
    if p.get('edition') not in ('0700', '1345', '1930'): errs.append('edition phải là 0700/1345/1930')
    if not re.fullmatch(r'\d{4}-\d{2}-\d{2} \d{2}:\d{2}', str(p.get('updated_vn', ''))): errs.append('updated_vn phải dạng "yyyy-mm-dd HH:MM"')
    if p.get('bias') not in BIAS: errs.append('bias phải là SELL/BUY/TWO_WAY/STAND_ASIDE')
    if p.get('lean') not in (None, 'SELL', 'BUY'): errs.append('lean phải là SELL/BUY hoặc bỏ trống')
    for k in ('day_type', 'headline', 'invalidation', 'next_update'): bi(p.get(k), k)
    if p.get('alert') is not None: bi(p['alert'], 'alert')
    mz = p.get('main_zone')
    if mz:
        if mz.get('side') not in SIDES: errs.append('main_zone.side sai')
        num(mz.get('lo'), 'main_zone.lo'); num(mz.get('hi'), 'main_zone.hi')
    for i, z in enumerate(p.get('zones') or []):
        if z.get('side') not in SIDES: errs.append(f'zones[{i}].side sai')
        num(z.get('lo'), f'zones[{i}].lo'); num(z.get('hi'), f'zones[{i}].hi'); bi(z.get('status'), f'zones[{i}].status')
    for i, t in enumerate(p.get('targets') or []):
        num(t.get('lo'), f'targets[{i}].lo'); num(t.get('hi'), f'targets[{i}].hi')
    for i, w in enumerate(p.get('watch') or []):
        num(w.get('lo'), f'watch[{i}].lo'); num(w.get('hi'), f'watch[{i}].hi'); bi(w.get('text'), f'watch[{i}].text')
    sc = p.get('scenarios') or []
    if not sc: errs.append('scenarios trống')
    for i, s in enumerate(sc):
        if s.get('side') not in SIDES: errs.append(f'scenarios[{i}].side sai')
        pr = s.get('prob')   # optional since 07/12/2026: plans from the V1 card carry no % (null / absent = no %)
        if pr is not None and (not isinstance(pr, (int, float)) or not 0 <= pr <= 100): errs.append(f'scenarios[{i}].prob 0–100 hoặc null')
        bi(s.get('text'), f'scenarios[{i}].text')
        for fld in ('path', 'route'):
            if s.get(fld) is not None and (not isinstance(s[fld], list) or not all(isinstance(v, (int, float)) for v in s[fld])):
                errs.append(f'scenarios[{i}].{fld} phải là danh sách số')
        br = s.get('branch')
        if br is not None and (not isinstance(br, dict) or not isinstance(br.get('at'), int) or not isinstance(br.get('to'), list)
                               or not all(isinstance(v, (int, float)) for v in br['to']) or not s.get('route') or not 0 <= br['at'] < len(s['route'])):
            errs.append(f'scenarios[{i}].branch phải dạng {{"at": chỉ số trong route, "to": [giá…]}}')
    for i, c in enumerate(p.get('context') or []):
        bi(c.get('k'), f'context[{i}].k'); bi(c.get('v'), f'context[{i}].v')
    for i, n in enumerate(p.get('news') or []):
        if n.get('impact') not in ('high', 'medium', 'low', 'holiday'): errs.append(f'news[{i}].impact sai')
        bi(n.get('text'), f'news[{i}].text')
    if p.get('chart') is not None:
        bi(p['chart'], 'chart')
        for lg in ('vi', 'en'):
            f = (p['chart'] or {}).get(lg)
            if f and not os.path.isfile(os.path.join(root, f)): errs.append(f'chart.{lg}: không có file {f}')
    if p.get('range'):
        num(p['range'].get('lo'), 'range.lo'); num(p['range'].get('hi'), 'range.hi')
    if p.get('void') is not None:
        num(p['void'], 'void')
        if mz and isinstance(p['void'], (int, float)) and ((mz.get('side') == 'SELL' and p['void'] <= mz.get('hi', 0)) or (mz.get('side') == 'BUY' and p['void'] >= mz.get('lo', 0))):
            errs.append('void: mốc huỷ phải nằm NGOÀI vùng chính về phía bất lợi (SELL: trên mép trên, BUY: dưới mép dưới)')

# history.json is generated by tools/build.py from data/plans + data/grades.json – only a light check here
h = load('history.json')
RES = (None, 'hit', 'void', 'no_touch', 'expired', 'aside', 'mixed', 'carried')
if h is not None:
    days = h.get('days')
    if not isinstance(days, list): errs.append('history.days phải là mảng')
    else:
        seen = set()
        for i, d in enumerate(days):
            k = (d.get('date'), d.get('edition'))
            if k in seen: errs.append(f'history: trùng {k}')
            seen.add(k)
            if d.get('result') not in RES: errs.append(f'history[{i}].result sai')
g = None
if os.path.isfile(os.path.join(root, 'data', 'grades.json')):
    g = load('grades.json')
    for k, v in (g or {}).items():
        if not re.fullmatch(r'\d{4}-\d{2}-\d{2}-(0700|1345|1930)', k) or not isinstance(v, dict) or v.get('result') not in RES[1:]:
            errs.append(f'grades.json: mục sai {k}')
for f in sorted(os.listdir(os.path.join(root, 'data', 'plans'))) if os.path.isdir(os.path.join(root, 'data', 'plans')) else []:
    if not re.fullmatch(r'\d{4}-\d{2}-\d{2}-(0700|1345|1930)\.json', f): errs.append(f'data/plans/{f}: tên file sai')

s = load('signals.json')
if s is not None:
    for k in ('active', 'closed'):
        if not isinstance(s.get(k), list): errs.append(f'signals.{k} phải là mảng')

# Q&A pages (data/learn/<en|ar>.json) and "why gold moved" (data/moves/<date>.json)
LEARN_EX = {'plan', 'zone', 'invalidation', 'session', 'track', 'context', 'news', 'scenarios'}
learn = {}
for lg in ('en', 'ar', 'zh-hant'):
    fp = os.path.join(root, 'data', 'learn', lg + '.json')
    if not os.path.isfile(fp): continue
    try: learn[lg] = json.load(open(fp, encoding='utf-8'))
    except Exception as e: errs.append(f'learn/{lg}.json: {e}'); continue
    seen = set()
    for i, x in enumerate(learn[lg]):
        w = f'learn.{lg}[{i}]'
        if not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+){0,8}', str(x.get('slug', ''))) or x.get('slug') in seen: errs.append(f'{w}: slug sai/trùng')
        seen.add(x.get('slug'))
        if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', str(x.get('publish', ''))): errs.append(f'{w}: publish phải dạng yyyy-mm-dd')
        for k in ('q', 'answer'):
            if not (isinstance(x.get(k), str) and x[k].strip()): errs.append(f'{w}: thiếu {k}')
        if x.get('example') not in LEARN_EX: errs.append(f'{w}: example sai')
moves = []
for f in sorted(os.listdir(os.path.join(root, 'data', 'moves'))) if os.path.isdir(os.path.join(root, 'data', 'moves')) else []:
    w = f'moves/{f}'
    if not re.fullmatch(r'\d{4}-\d{2}-\d{2}\.json', f): errs.append(f'{w}: tên file sai'); continue
    try: m = json.load(open(os.path.join(root, 'data', 'moves', f), encoding='utf-8'))
    except Exception as e: errs.append(f'{w}: {e}'); continue
    moves.append((w, m))
    for k in ('open', 'close', 'high', 'low'): num(m.get(k), f'{w}.{k}')
    if m.get('reasons'):
        if m.get('headline') is not None: bi(m['headline'], f'{w}.headline')
        for i, r in enumerate(m['reasons']): bi(r, f'{w}.reasons[{i}]')

# --- safety: website text must be plain text, no links/markup/secrets, sane sizes ---
BAD = re.compile(r'<|>|javascript:|data:|https?://|www\.|@[a-z0-9_]{3,}|gmail|token|api[_-]?key|password|secret|-100\d{6,}', re.I)
def walk(o, where):
    if isinstance(o, dict):
        for k2, v in o.items(): walk(v, f'{where}.{k2}')
    elif isinstance(o, list):
        for i, v in enumerate(o): walk(v, f'{where}[{i}]')
    elif isinstance(o, str):
        if len(o) > 600: errs.append(f'{where}: chữ quá dài ({len(o)} ký tự)')
        if not where.endswith(('.chart.vi', '.chart.en')) and BAD.search(o):
            errs.append(f'{where}: có ký tự/link/thông tin nhạy cảm không được phép: {BAD.search(o).group(0)!r}')
for name, obj in (('latest', p), ('signals', s)):
    if obj is not None: walk(obj, name)
for lg, items in learn.items(): walk(items, 'learn.' + lg)
for w, m in moves: walk({k: v for k, v in m.items() if k != 'sources'}, w); walk([x for x in m.get('sources') or [] if isinstance(x, str)], w + '.sources')
if p and p.get('chart'):
    for lg in ('vi', 'en'):
        f = p['chart'].get(lg, '')
        if not re.fullmatch(r'data/charts/\d{4}-\d{2}-\d{2}-(0700|1345|1930)-(vi|en)\.png', f or ''):
            errs.append(f'chart.{lg}: đường dẫn ảnh không hợp lệ ({f!r})')
for name in ('latest.json', 'history.json', 'signals.json'):
    fp = os.path.join(root, 'data', name)
    if os.path.isfile(fp) and os.path.getsize(fp) > 2_000_000: errs.append(f'{name}: file quá lớn')

if errs:
    print('LỖI:\n- ' + '\n- '.join(errs)); sys.exit(1)
print('OK')
