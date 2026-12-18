"""Build profile cards from the public repository list and Platane's SVG grid."""
from collections import Counter
from html import escape
import json
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET


def grid(svg):
    root = ET.fromstring(svg)
    levels = dict(re.findall(r'\.c\.(c\w+)\s*\{\s*fill:\s*var\(--c([1-4])\)', svg))
    points = {}
    for rect in root.iter('{http://www.w3.org/2000/svg}rect'):
        classes = rect.get('class', '').split()
        if 'c' not in classes:
            continue
        x, y = (int(rect.get(k)) // 16 for k in ('x', 'y'))
        points[x, y] = int(levels[classes[1]]) if len(classes) > 1 else 0
    if not 360 <= len(points) <= 371 or max(points)[0] != 52 or not any(points.values()):
        raise ValueError('Unexpected or empty snake grid. Keep the last good cards.')
    return points


def chart(points):
    colors = ['#202840', '#6856aa', '#bea6ff', '#75eaff', '#ffc2ea']
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 990 310" width="990" height="310">',
             '<title>Contribution levels by week, oldest on the left</title>',
             '<rect width="990" height="310" fill="#070b18" rx="22"/>']
    for (w, d), level in sorted(points.items(), key=lambda item: (item[0][1],item[0][0])):
        x, y = 132 + 15*w - 15*d, 184 - 2*w + d*10
        h = 3 + level * 16
        parts.append(f'<g transform="translate({x} {y-h})" fill="{colors[level]}">'
                     f'<path d="M-14 2l14 6v{h}l-14 -6z" opacity=".72"/>'
                     f'<path d="M0 8l14 -10v{h}l-14 10z" opacity=".42"/>'
                     '<path d="M-14 2L0 -8 14 -2 0 8Z"/></g>')
    parts.append('<g fill="#c0c9df" font-family="monospace" font-size="19"><text x="28" y="43">52 WEEKS</text><text x="710" y="280">Less</text><text x="910" y="280">More</text></g>')
    for i,c in enumerate(colors):
        parts.append(f'<rect x="{775+25*i}" y="264" width="18" height="18" rx="4" fill="{c}"/>')
    return ''.join(parts)+'</svg>'


def stats(points, repos):
    run = longest = days = 0
    for k in sorted(points):
        run = run+1 if points[k] else 0
        days += bool(points[k])
        longest = max(longest,run)
    languages = Counter(r['language'] for r in repos if r.get('language'))
    top = sorted(languages, key=lambda s:(-languages[s],s))[:3]
    if not repos or not top:
        raise ValueError('No public repository data')
    print(len(repos), 'public repos,', days, 'active days, longest streak', longest, top)
    s = '<svg xmlns="http://www.w3.org/2000/svg" width="900" height="210" viewBox="0 0 900 210"><g font-family="Arial,sans-serif" text-anchor="middle">'
    for i,(label,value,color) in enumerate([('Public repos',len(repos),'#bea6ff'),('Active days',days,'#75eaff'),('Best streak',str(longest)+' days','#ffc2ea')]):
        s+=f'<g transform="translate({150+i*300} 0)"><rect x="-145" width="290" height="135" rx="18" fill="#070b18"/><text y="61" font-size="46" font-weight="bold" fill="{color}">{value}</text><text y="108" fill="#f8fafc" font-size="31">{label}</text></g>'
    return s+'<rect x="5" y="145" width="890" height="64" rx="14" fill="#151c32"/><text x="450" y="187" font-size="29" fill="#c0c9df">Top languages  ·  '+escape('  /  '.join(top))+'</text></g></svg>'


if __name__=='__main__':
    folder=Path(sys.argv[1])
    points=grid((folder/'snake.svg').read_text())
    assert points == grid((folder/'snake-dark.svg').read_text())
    repos=json.loads(Path(sys.argv[2]).read_text())
    for name,svg in [('stats',stats(points,repos)),('graph',chart(points))]:
        ET.fromstring(svg)
        (folder/(name+'.svg')).write_text(svg)
