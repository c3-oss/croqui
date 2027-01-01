"""Plot the last observed camera position over wall time. Run beside the CSVs."""
import csv
import math
from pathlib import Path


def read(label):
    with Path('walk-' + label + '.csv').open() as src:
        rows = [
            (int(r['start_ms']), float(r['z_m']) - 1.8) for r in csv.DictReader(src)
        ]
    start = next(i for i, (_, meters) in enumerate(rows) if meters > 0) - 1
    return [((t - rows[start][0])/1000, z) for t, z in rows[start:]]


before, after = read('before'), read('after')
span = math.ceil(max(before[-1][0], after[-1][0]))


def x(seconds):
    return 87 + seconds * 835 / span


def y(meters):
    return 326 - meters * 37


svg = ['''<svg xmlns="http://www.w3.org/2000/svg" width="960" height="400" viewBox="0 0 960 400">
<rect width="960" height="400" rx="12" fill="#201c1a"/>
<g font-family="DejaVu Sans, sans-serif" font-size="15" fill="#eee4d7">
<text x="34" y="40" font-weight="bold" font-size="21">First walk from the living room to the street</text>
<text x="34" y="68" fill="#c9bfb4">Distance walked (m)</text>
<text x="922" y="378" text-anchor="end" fill="#c9bfb4">Time from the start of movement (s)</text>
''']
for z in (0, 2, 4, 6):
    svg.append(f'<path stroke="#50473e" d="M87 {y(z)}H922"/>')
    svg.append(f'<text x="65" y="{y(z)+5}" text-anchor="end">{z}</text>')
for t in range(0, span + 1, max(1, round(span/7))):
    svg.append(f'<text x="{x(t)}" y="351" text-anchor="middle">{t}</text>')
svg.append(f'<path stroke="#86776a" stroke-dasharray="3 4" d="M87 {y(1.46)}H922"/>')
for line, label, color, legend in [
    (before, 'Before', '#ffab71', 696), (after, 'After', '#79e0cf', 822)
]:
    path = f'M{x(0)} {y(0)}' + ''.join(f'H{x(t):.2f}V{y(z):.2f}' for t, z in line[1:])
    svg.append(f'<path stroke="{color}" stroke-width="3" d="{path}" fill="none"/>')
    svg.append(f'<path stroke="{color}" stroke-width="4" d="M{legend} 36h23"/>')
    svg.append(f'<text x="{legend+32}" y="41">{label}</text>')
gap, left, right = max((b[0] - a[0], a[0], b[0]) for a, b in zip(before,before[1:]))
svg.append(f'<text x="{x((left+right)/2)}" y="{y(1.46)-9}" text-anchor="middle" fill="#ffba89">{gap:.2f} s between draws at the door</text>')
svg.append('</g></svg>')
print(''.join(svg))
