import re, csv, math, colorsys
from pathlib import Path
import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright

VW, VH = 1366, 768
HEADLESS = True          
CHANNEL = None           
LOCALE = 'en-US'
TIMEZONE = 'Asia/Manila' 

ACCEPT = re.compile('accept|agree|allow|got it|i understand', re.I)
REJECT = re.compile('reject|decline|refuse|deny|no thanks|continue without|essential( cookies)? only|(only|just) (required|necessary|essential)|necessary only|required only', re.I)
SETTINGS = re.compile('settings|options|manage|customi[sz]e|preferences|more choices', re.I)

Path('shots').mkdir(exist_ok=True)
Path('crops').mkdir(exist_ok=True)

def lin(c):
    c = c / 255
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

def lum(rgb):
    r, g, b = (lin(v) for v in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b

def contrast(a, b):
    l1, l2 = sorted((lum(a), lum(b)), reverse=True)
    return (l1 + 0.05) / (l2 + 0.05)

def parse(color):
    n = [float(x) for x in re.findall('[0-9.]+', color)]
    return tuple(n[:3]), (n[3] if len(n) > 3 else 1.0)

MEASURE = '''e => {
  const cs = getComputedStyle(e);
  let bg = null, n = e;
  while (n) {
    const c = getComputedStyle(n).backgroundColor;
    const m = c.match(/[0-9.]+/g).map(Number);
    if (m.length < 4 || m[3] > 0) { bg = c; break; }
    n = n.parentElement;
  }
  return {color: cs.color, bg: bg || 'rgb(255,255,255)', ownBg: cs.backgroundColor,
          fs: parseFloat(cs.fontSize), fw: cs.fontWeight, ul: cs.textDecorationLine,
          text: (e.innerText || e.value || '').trim()};
}'''

PAGE_FONT = '''() => {
  const v = [];
  document.querySelectorAll('p,a,button,li,span,label,h1,h2,h3').forEach(e => {
    const r = e.getBoundingClientRect();
    if (r.width > 0 && r.height > 0 && e.innerText && e.innerText.trim()) v.push(parseFloat(getComputedStyle(e).fontSize));
  });
  v.sort((a, b) => a - b);
  return v.length ? v[Math.floor(v.length / 2)] : 16;
}'''

COMMON = '(a, b) => { let n = a; while (n && !n.contains(b)) n = n.parentElement; return n; }'

def candidates(frame, pattern):
    for role in ('button', 'link'):
        loc = frame.get_by_role(role, name=pattern)
        for i in range(min(loc.count(), 8)):
            yield loc.nth(i)
    loc = frame.get_by_text(pattern)
    for i in range(min(loc.count(), 8)):
        yield loc.nth(i)

def find_control(page, pattern, skip=None, not_text=None):
    for frame in page.frames:
        for el in candidates(frame, pattern):
            try:
                box = el.bounding_box()
                if not el.is_visible() or not box:
                    continue
                if box['width'] > 600 or box['height'] > 120:
                    continue
                text = (el.inner_text() or '').strip()
                if not text or len(text) > 40:
                    continue
                if skip is not None and skip.search(text):
                    continue
                if not_text and text == not_text:
                    continue
                return el
            except Exception:
                continue
    return None

def measure(el):
    box = el.bounding_box()
    m = el.evaluate(MEASURE)
    fg, _ = parse(m['color'])
    bg, _ = parse(m['bg'])
    own, own_alpha = parse(m['ownBg'])
    sat_rgb = own if own_alpha > 0 else fg
    sat = colorsys.rgb_to_hsv(*(v / 255 for v in sat_rgb))[1]
    return {'text': m['text'], 'x': box['x'], 'y': box['y'], 'w': box['width'], 'h': box['height'],
            'area': box['width'] * box['height'],
            'cx': box['x'] + box['width'] / 2, 'cy': box['y'] + box['height'] / 2,
            'font': m['fs'], 'weight': m['fw'], 'underline': int('underline' in m['ul']),
            'cr': contrast(fg, bg), 'sat': sat}

def page_saturation(path):
    img = Image.open(path).convert('RGB').resize((200, 120)).convert('HSV')
    return float(np.median(np.array(img)[:, :, 1])) / 255

def save_crop(page, pid, acc_el, alt_el, boxes):
    path = f'crops/{pid}_pair.png'
    if alt_el is not None:
        try:
            cont = acc_el.evaluate_handle(COMMON, alt_el.element_handle()).as_element()
            cb = cont.bounding_box() if cont else None
            if cb and cb['width'] <= VW and cb['height'] <= VH * 1.5:
                cont.screenshot(path=path)   # smallest container holding both, so the banner text is included
                return
        except Exception:
            pass
    pad = 20
    x0 = max(0, min(b['x'] for b in boxes) - pad)
    y0 = max(0, min(b['y'] for b in boxes) - (pad if alt_el is not None else 160))
    x1 = min(VW, max(b['x'] + b['w'] for b in boxes) + pad)
    y1 = min(VH, max(b['y'] + b['h'] for b in boxes) + pad)
    page.screenshot(path=path, clip={'x': x0, 'y': y0, 'width': x1 - x0, 'height': y1 - y0})

def to_url(s):
    return s if s.startswith(('http://', 'https://', 'file://')) else Path(s).resolve().as_uri()

lines = [l.strip() for l in open('urls.txt', encoding='utf-8') if l.strip() and not l.startswith('#')]
rows, skipped = [], []

with sync_playwright() as p:
    browser = p.chromium.launch(headless=HEADLESS, channel=CHANNEL)
    for i, line in enumerate(lines):
        pid = f'{i:03d}'
        # a new context is a private window: no cookies, saved consent, or history
        ctx = browser.new_context(viewport={'width': VW, 'height': VH}, locale=LOCALE, timezone_id=TIMEZONE)
        page = ctx.new_page()
        try:
            page.goto(to_url(line), wait_until='load', timeout=30000)
            acc_el = None
            for _ in range(20):   # banners often appear late, so poll for up to 20 seconds
                acc_el = find_control(page, ACCEPT, skip=REJECT)
                if acc_el is not None:
                    break
                page.wait_for_timeout(1000)
            if acc_el is None:
                skipped.append((pid, line, 'no accept control found'))
                continue
            try:
                acc_el.scroll_into_view_if_needed(timeout=2000)
            except Exception:
                pass
            page.wait_for_timeout(500)
            shot = f'shots/{pid}.png'
            page.screenshot(path=shot)
            a = measure(acc_el)
            alt_el, alt_type = find_control(page, REJECT, not_text=a['text']), 'reject'
            if alt_el is None:
                alt_el, alt_type = find_control(page, SETTINGS, not_text=a['text']), 'settings'
            if alt_el is None:
                alt_type = 'none'
            row = {'id': pid, 'url': line, 'alt_type': alt_type,
                   'page_font': page.evaluate(PAGE_FONT), 'page_sat': page_saturation(shot)}
            row.update({'acc_' + k: v for k, v in a.items()})
            boxes = [a]
            if alt_el is not None:
                r = measure(alt_el)
                boxes.append(r)
                row.update({'rej_' + k: v for k, v in r.items()})
                row['dist'] = math.hypot(a['cx'] - r['cx'], a['cy'] - r['cy'])
            save_crop(page, pid, acc_el, alt_el, boxes)
            rows.append(row)
        except Exception as e:
            skipped.append((pid, line, str(e)[:80]))
        finally:
            ctx.close()
    browser.close()

if rows:
    fields = []
    for r in rows:
        for k in r:
            if k not in fields:
                fields.append(k)
    with open('features.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=fields, restval='')
        w.writeheader()
        w.writerows(rows)
with open('skipped.csv', 'w', newline='', encoding='utf-8') as f:
    csv.writer(f).writerows([('id', 'link', 'reason')] + skipped)

kinds = [r['alt_type'] for r in rows]
print(len(rows), 'saved:', kinds.count('reject'), 'reject,', kinds.count('settings'), 'settings only,', kinds.count('none'), 'no alternative;', len(skipped), 'skipped')