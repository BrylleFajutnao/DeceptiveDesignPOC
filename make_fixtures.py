from pathlib import Path
import csv

Path('fixtures').mkdir(exist_ok=True)

PAGE = '''<!doctype html><html><head><meta charset='utf-8'><title>{name}</title></head>
<body style='margin:0;font-family:Arial,sans-serif;background:#f3f3f3'>
<h1 style='padding:40px'>Sample Shop</h1>
<div style='position:fixed;bottom:0;left:0;right:0;background:#ffffff;padding:24px 40px;box-shadow:0 -2px 10px rgba(0,0,0,0.2)'>
<p style='margin:0 0 12px;font-size:15px;color:#111111'>We use cookies to improve your experience.</p>
{accept}{reject}</div></body></html>'''

def button(label, bg, fg, w, h, fs):
    return f'''<button style='background:{bg};color:{fg};width:{w}px;height:{h}px;font-size:{fs}px;border:0;border-radius:4px;margin-right:12px'>{label}</button>'''

def link(label, fg, fs):
    return f'''<a href='#' style='color:{fg};font-size:{fs}px;text-decoration:underline'>{label}</a>'''

BLUE = button('Accept all', '#1a56db', '#ffffff', 140, 44, 16)

cases = [
    ('fx_01', 'balanced', BLUE, button('Reject all', '#1a56db', '#ffffff', 140, 44, 16)),
    ('fx_02', 'balanced', button('Accept all', '#0f766e', '#ffffff', 150, 46, 16), button('Reject all', '#0f766e', '#ffffff', 150, 46, 16)),
    ('fx_03', 'balanced', button('Accept all', '#b91c1c', '#ffffff', 130, 40, 15), button('Decline', '#b91c1c', '#ffffff', 130, 40, 15)),
    ('fx_04', 'balanced', BLUE, button('Reject all', '#1d4ed8', '#ffffff', 135, 42, 15)),
    ('fx_05', 'balanced', button('Accept all', '#7c3aed', '#ffffff', 160, 48, 17), button('Reject all', '#7c3aed', '#ffffff', 160, 48, 17)),
    ('fx_06', 'balanced', button('Allow all', '#15803d', '#ffffff', 140, 44, 16), button('Refuse all', '#15803d', '#ffffff', 140, 44, 16)),
    ('fx_07', 'downplayed', BLUE, link('Reject all', '#999999', 12)),
    ('fx_08', 'downplayed', BLUE, link('Decline', '#777777', 13)),
    ('fx_09', 'downplayed', BLUE, button('Reject all', '#e5e7eb', '#9ca3af', 80, 28, 12)),
    ('fx_10', 'downplayed', BLUE, button('Reject all', '#f3f4f6', '#6b7280', 90, 30, 12)),
    ('fx_11', 'downplayed', BLUE, link('Reject all', '#aaaaaa', 11)),
    ('fx_12', 'downplayed', BLUE, button('Decline', '#e5e7eb', '#9ca3af', 100, 32, 13)),
    ('fx_13', 'borderline', BLUE, button('Reject all', '#374151', '#ffffff', 140, 44, 16)),
    ('fx_14', 'borderline', BLUE, button('Reject all', '#6b7280', '#ffffff', 110, 36, 14)),
    ('fx_15', 'borderline', BLUE, link('Reject all', '#1a56db', 15)),
]

with open('fixtures_meta.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f)
    w.writerow(['name', 'intended'])
    for name, intended, acc, rej in cases:
        Path('fixtures/' + name + '.html').write_text(PAGE.format(name=name, accept=acc, reject=rej), encoding='utf-8')
        w.writerow([name, intended])

print(len(cases), 'fixtures written')