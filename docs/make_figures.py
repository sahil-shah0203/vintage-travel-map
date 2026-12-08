"""Build the README images from the example renders.

  python -m atlas render examples/payal-and-kabir/map.yaml --trace Barcelona Paris Rome
  python -m atlas render examples/honeymoon/map.yaml
  python -m atlas render examples/payal-and-kabir/map.yaml --draft --out out/stages-run --stages 18 43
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


INK, MUTED = '#4f4334', '#9a8f7c'


def stages_strip(folder):
    """The same patch of map after each pipeline stage, in a 4 x 2 grid."""
    shots = sorted(folder.glob('*.png'))
    if not shots:
        return
    captions = {'1-paper': 'paper texture + ocean wash', '2-colour': 'DSATUR country colours',
                '3-edge-tint': 'border tint bands', '4-terrain': 'shaded relief + ink grain',
                '5-type': 'type placement', '6-linework': 'linework broken around type',
                '7-finished': 'finished'}
    fig, axes = plt.subplots(2, 4, figsize=(16, 5.9), dpi=170)
    for ax in axes.flat:
        ax.set_axis_off()
    for k, (ax, path) in enumerate(zip(axes.flat, shots)):
        ax.imshow(Image.open(path))
        ax.set_title(f'{k + 1}.  {captions.get(path.stem, path.stem)}', fontsize=11, color=INK, loc='left')
    axes.flat[-1].text(.5, .5, 'python -m atlas render map.yaml\n--stages 18 43',
                       ha='center', va='center', family='monospace', fontsize=11, color=MUTED,
                       transform=axes.flat[-1].transAxes)
    fig.tight_layout()
    fig.savefig(IMAGES / 'pipeline-stages.jpg', facecolor='white', pil_kwargs={'quality': 88})
    plt.close(fig)


def adjacency_graph(spec):
    """The neighbour graph the colouring runs on: one node per country, one edge per shared border."""
    from atlas.geography import load, compound_path
    from atlas.palette import colors_for
    from atlas.projection import map_bounds
    from matplotlib.patches import PathPatch
    countries, _ = load()
    colors, info = colors_for(countries)
    left, bottom, right, top = map_bounds()
    fig = plt.figure(figsize=(16, 16 * (top - bottom) / (right - left)), dpi=170, facecolor='white')
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_axis_off()
    parts, color_of = {}, {}
    for row, color in zip(countries.itertuples(), colors):
        if row.ADM0_A3 == 'ATA':
            continue
        ax.add_patch(PathPatch(compound_path(row.geometry), facecolor=color, alpha=.35, edgecolor='white', lw=.3))
        geoms = getattr(row.geometry, 'geoms', [row.geometry])
        parts[row.ADM0_A3] = sorted(geoms, key=lambda g: -g.area)
        color_of[row.ADM0_A3] = color
    # One node per country (its biggest piece); an edge joins the two pieces that actually touch,
    # so France meets Brazil in French Guiana rather than across the Atlantic.
    node = {c: g[0].representative_point() for c, g in parts.items()}
    extra = {}
    degree = {}
    for a, b in info['graph']:
        if a not in parts or b not in parts:
            continue
        degree[a] = degree.get(a, 0) + 1; degree[b] = degree.get(b, 0) + 1
        pa = min(parts[a], key=lambda g: g.distance(parts[b][0].union(parts[b][-1]) if len(parts[b]) > 1 else parts[b][0]))
        pb = min(parts[b], key=lambda g: g.distance(pa))
        pa = min(parts[a], key=lambda g: g.distance(pb))
        ends = []
        for code, piece in ((a, pa), (b, pb)):
            if piece is parts[code][0]:
                ends.append(node[code])
            else:
                pt = piece.representative_point(); extra.setdefault(code, []).append(pt); ends.append(pt)
        ax.plot([ends[0].x, ends[1].x], [ends[0].y, ends[1].y], color=INK, lw=.45, alpha=.55, zorder=3)
    for code, pt in node.items():
        ax.scatter(pt.x, pt.y, s=6 + 5 * degree.get(code, 0), color=color_of[code], edgecolor=INK, lw=.5, zorder=4)
    for code, pts in extra.items():
        for pt in pts:
            ax.scatter(pt.x, pt.y, s=10, color=color_of[code], edgecolor=INK, lw=.5, zorder=4)
    ax.set_xlim(left, right); ax.set_ylim(bottom + .12 * (top - bottom), top)
    ax.text(.012, .03, f'{len(countries)} countries  ·  {info["edges"]} borders  ·  6 colours  ·  0 neighbours alike',
            transform=ax.transAxes, fontsize=13, color=INK,
            bbox=dict(facecolor='white', edgecolor='none', pad=4), zorder=6)
    fig.savefig(IMAGES / 'adjacency-graph.jpg', facecolor='white', pil_kwargs={'quality': 88})
    plt.close(fig)


def projections():
    """Why Gall stereographic: Greenland vs Africa in three projections."""
    import geopandas as gpd
    from shapely.geometry import box as sbox
    world = gpd.read_file(next((ROOT / 'data' / 'ne_50m_admin_0_countries').glob('*.shp')))
    world = world[world.ADM0_A3 != 'ATA']
    world = gpd.clip(world, sbox(-179.9, -60, 179.9, 83.8))
    options = [('Mercator', 'EPSG:3857', 'web maps'), ('Gall stereographic', '+proj=gall', 'this project'),
               ('Equal Earth', '+proj=eqearth', 'true areas')]
    fig, axes = plt.subplots(1, 3, figsize=(16, 4.6), dpi=170)
    for ax, (name, crs, note) in zip(axes, options):
        w = world.to_crs(crs)
        grl, afr = w[w.ADM0_A3 == 'GRL'], w[w.CONTINENT == 'Africa']
        ratio = grl.area.sum() / afr.area.sum()
        w.plot(ax=ax, color='#e2d8c3', edgecolor='white', lw=.2)
        afr.plot(ax=ax, color='#c9a26b'); grl.plot(ax=ax, color='#5e7280')
        ax.set_axis_off(); ax.set_aspect('equal'); ax.set_anchor('N')
        bold = name == 'Gall stereographic'
        ax.set_title(f'{name}  ({note})\nGreenland shown at {ratio:.0%} of Africa', fontsize=12,
                     color=INK, fontweight='bold' if bold else 'normal')
    fig.text(.5, .02, 'Real size: Greenland is 7% of Africa. Gall keeps the shapes familiar and the poles from ballooning.',
             ha='center', fontsize=11, color=MUTED)
    fig.tight_layout(rect=(0, .05, 1, 1))
    fig.savefig(IMAGES / 'projections.jpg', facecolor='white', pil_kwargs={'quality': 88})
    plt.close(fig)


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
    stages_strip(ROOT / 'out' / 'stages-run' / 'stages')
    adjacency_graph(spec)
    projections()
    print('Wrote', ', '.join(sorted(p.name for p in IMAGES.iterdir())))


if __name__ == '__main__':
    main()
