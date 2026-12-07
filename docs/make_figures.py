"""Build the README images from the example renders.

  python -m atlas render examples/payal-and-kabir/map.yaml --trace Barcelona Paris Rome
  python -m atlas render examples/honeymoon/map.yaml
  python docs/make_figures.py
"""
import json
import sys
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from atlas import config as C          # noqa: E402
from atlas.spec import load            # noqa: E402

Image.MAX_IMAGE_PIXELS = None
IMAGES = ROOT / 'docs' / 'images'
DPI = 300


def page_xy(lon, lat):
    from atlas.projection import project, map_bounds
    left, bottom, right, top = map_bounds()
    x, y = project(lon, lat)
    px = (C.WIDTH - C.MAP_WIDTH) / 2 + (x - left) / (right - left) * C.MAP_WIDTH
    py = C.FINAL_MAP_BOTTOM + (y - bottom) / (top - bottom) * C.FINAL_MAP_HEIGHT
    return float(px), float(py)


def crop(im, cx, cy, w, h, name, width=None):
    """Crop a box (page inches, centre + size) out of a 300 DPI render."""
    box = [round((cx - w / 2) * DPI), round((C.HEIGHT - cy - h / 2) * DPI),
           round((cx + w / 2) * DPI), round((C.HEIGHT - cy + h / 2) * DPI)]
    out = im.crop(box)
    if width:
        out = out.resize((width, round(out.height * width / out.width)), Image.Resampling.LANCZOS)
    out.save(IMAGES / name, quality=88)


def main():
    IMAGES.mkdir(parents=True, exist_ok=True)
    spec = load(ROOT / 'examples/payal-and-kabir/map.yaml')
    C.setup(*spec.page)
    out = ROOT / 'out' / spec.slug
    im = Image.open(out / 'map.png').convert('RGB')
    im.resize((2400, round(im.height * 2400 / im.width)), Image.Resampling.LANCZOS).save(IMAGES / 'hero.jpg', quality=88)

    crop(im, *page_xy(12, 47), 3.2, 2.1, 'detail-europe.jpg')
    crop(im, *page_xy(80, 23), 2.6, 2.1, 'detail-india.jpg')
    crop(im, *page_xy(-79, 39), 3.0, 2.0, 'detail-us-northeast.jpg')
    crop(im, *page_xy(-72, 19), 3.0, 2.0, 'detail-caribbean.jpg')
    crop(im, *page_xy(86, 33), 3.0, 2.0, 'detail-terrain.jpg')
    crop(im, C.WIDTH / 2, C.HEIGHT - 1.0, 9.5, 1.5, 'detail-title.jpg', width=1900)
    crop(im, C.WIDTH - 1.55, C.HEIGHT - 1.05, 1.6, 1.6, 'detail-compass.jpg')
    lx, _ = page_xy(-169.3, 0)
    _, ly = page_xy(0, -53)
    crop(im, lx + 2.6, ly, 5.0, 2.1, 'detail-legend.jpg')

    honey = Image.open(ROOT / 'out' / 'honeymoon' / 'preview.jpg')
    honey.save(IMAGES / 'example-honeymoon.jpg', quality=88)

    traces = sorted(out.glob('trace-*.png'))
    if traces:
        report = json.loads((out / 'report.json').read_text(encoding='utf-8'))
        how = {c['name'].lower().replace(' ', '-'): c['placement'] for c in report['labels']['cities']}
        fig, axes = plt.subplots(1, len(traces), figsize=(4.2 * len(traces), 3.4), dpi=200)
        for ax, path in zip(axes if len(traces) > 1 else [axes], traces):
            key = path.stem.replace('trace-', '')
            ax.imshow(Image.open(path)); ax.set_axis_off()
            result = 'name placed' if how.get(key) == 'beside' else 'faint pin dot only'
            ax.set_title(f'{key.replace("-", " ").title()}  →  {result}', fontsize=10, color='#333')
        fig.legend(handles=[Patch(edgecolor='#1d4f8f', facecolor='none', lw=1.5, label='best (dashed: still crosses, so dot only)'),
                            Patch(edgecolor='#4c8c4a', facecolor='none', label='clear'),
                            Patch(edgecolor='#d08a2a', facecolor='none', label='letters would cross a border/coast'),
                            Patch(edgecolor='#b8483c', facecolor='none', label='blocked by other type')],
                   loc='lower center', ncol=4, frameon=False, fontsize=9)
        fig.tight_layout(rect=(0, .08, 1, 1))
        fig.savefig(IMAGES / 'label-placement.png', facecolor='white')
    print('Wrote', ', '.join(sorted(p.name for p in IMAGES.iterdir())))


if __name__ == '__main__':
    main()
