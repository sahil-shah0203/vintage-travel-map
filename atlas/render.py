"""The full pipeline: settings file in, print-ready poster out."""
import json
import time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from PIL import Image
from matplotlib.colors import to_rgb
from matplotlib.patches import PathPatch, Rectangle, Polygon as MplPolygon
from matplotlib.transforms import Bbox
from shapely.geometry import box
from shapely.ops import unary_union
from . import config as C


def _mix(c, other, t):
    return tuple(np.array(to_rgb(c)) * (1 - t) + np.array(to_rgb(other)) * t)


def _fills(ax, countries, colors, inch, compound_path):
    """Faded fills, then a soft band of each country's full colour just inside its borders."""
    for row, color in zip(countries.itertuples(), colors):
        code = row.ADM0_A3
        ax.add_patch(PathPatch(compound_path(row.geometry),
                               facecolor=color if code == 'ATA' else _mix(color, C.PAPER, C.FILL_FADE),
                               edgecolor='none', zorder=2, gid='country-' + code))
        if code == 'ATA':
            continue
        geom = row.geometry.simplify(.0015 * inch)
        edge = geom.boundary
        for k, w in enumerate(np.geomspace(.008, .07, 10)):
            band = geom.intersection(edge.buffer(w * inch, resolution=4))
            if band.is_empty or band.geom_type not in ('Polygon', 'MultiPolygon'):
                continue
            ax.add_patch(PathPatch(compound_path(band), facecolor=color, edgecolor='none',
                                   alpha=C.EDGE_TINT_ALPHA, zorder=2.1, gid=f'edge-tint-{code}-{k}'))


def _coastal_tint(ax, land, inch, compound_path):
    simple = land.simplify(.003 * inch)
    for d in (.14, .08, .04):
        ax.add_patch(PathPatch(compound_path(simple.buffer(d * inch, resolution=6)), facecolor=C.OCEAN_WASH,
                               edgecolor='none', alpha=C.OCEAN_COAST_ALPHA, zorder=1.1, gid=f'coastal-tint-{d}'))


def _draw_trace(ax, t, dropped):
    """Overlay the candidate name positions the labeller considered (for the docs)."""
    colors = {'clear': '#4c8c4a', 'crosses a line': '#d08a2a', 'blocked': '#b8483c'}
    patches = []
    for fp, status, score in t['candidates']:
        patches.append(ax.add_patch(MplPolygon(np.asarray(fp.exterior.coords), closed=True, fill=False,
                                               edgecolor=colors[status], lw=.35, alpha=.9, zorder=40)))
    if t['best'] is not None:
        patches.append(ax.add_patch(MplPolygon(np.asarray(t['best'].exterior.coords), closed=True, fill=False,
                                               edgecolor='#1d4f8f', lw=.9, zorder=41,
                                               linestyle=(0, (2, 1.5)) if dropped else '-')))
    return patches


def render(spec, out_dir, draft=False, trace=(), stages=None):
    """stages: optional (lon, lat) to snapshot that patch of map after each pipeline stage."""
    started = time.time()
    C.setup(*spec.page, palette=spec.palette)
    # Imported after setup(): these read page geometry.
    from .geography import load, linework, compound_path, subdivision_lines
    from .palette import colors_for
    from .projection import project, map_bounds
    from .terrain import ensure_layers
    from .finishing import parallels, water_lines
    from .labels import Labeller
    from . import ornaments as O

    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    left, bottom, right, top = map_bounds()
    inch = (right - left) / C.MAP_WIDTH
    print('Loading geography', flush=True)
    countries, lakes = load()
    colors, coloring = colors_for(countries)
    paper, terrain, grain_path = ensure_layers(countries)

    fig = plt.figure(figsize=(C.WIDTH, C.HEIGHT), dpi=300, facecolor=C.PAPER)
    background = fig.add_axes([0, 0, 1, 1]); background.set_gid('layer-paper')
    background.imshow(Image.open(paper), aspect='auto', interpolation='none')
    background.add_patch(Rectangle((C.FRAME_INNER / C.WIDTH, C.FRAME_INNER / C.HEIGHT),
                                   1 - 2 * C.FRAME_INNER / C.WIDTH, 1 - 2 * C.FRAME_INNER / C.HEIGHT,
                                   transform=background.transAxes, facecolor=C.OCEAN_WASH,
                                   alpha=C.OCEAN_BASE_ALPHA, lw=0, gid='ocean-wash'))
    background.set_axis_off()
    snap = _stage_snapper(fig, out_dir, stages)
    ax = fig.add_axes([(C.WIDTH - C.MAP_WIDTH) / 2 / C.WIDTH, C.FINAL_MAP_BOTTOM / C.HEIGHT,
                       C.MAP_WIDTH / C.WIDTH, C.FINAL_MAP_HEIGHT / C.HEIGHT])
    ax.set_gid('layer-geography'); ax.set_axis_off(); ax.patch.set_alpha(0)
    land = unary_union(list(countries.geometry))
    print('Colour, edge tint and terrain', flush=True)
    _coastal_tint(ax, land, inch, compound_path)
    _fills(ax, countries, colors, inch, compound_path)
    ax.imshow(Image.open(terrain), extent=[left, right, bottom, top], origin='upper', interpolation='none',
              zorder=3, alpha=C.RELIEF_ALPHA).set_gid('layer-terrain')
    ax.imshow(Image.open(grain_path), extent=[left, right, bottom, top], origin='upper', interpolation='none',
              zorder=3.5).set_gid('layer-ink-grain')
    ax.set_xlim(left, right); ax.set_ylim(bottom, top); ax.set_aspect('auto')
    canvas, xy = O.prepare_canvas(fig, ax, project)
    fig.canvas.draw()
    if snap:
        # Replay the layers already drawn, one stage at a time, then restore everything.
        snap.xy = xy
        layers = list(ax.patches) + list(ax.images)
        for a in layers: a.set_visible(False)
        snap('1-paper')
        for p in ax.patches:
            p.set_visible(p.get_gid().startswith(('country-', 'coastal-tint')))
        snap('2-colour')
        for p in ax.patches: p.set_visible(True)
        snap('3-edge-tint')
        for a in layers: a.set_visible(True)
        snap('4-terrain')

    print('Placing type', flush=True)
    legend_c = O.legend_center(canvas, xy, ax, land, spec.legend_position)
    reserved = [O.legend_box(canvas, legend_c), O.compass_box(canvas)] + O.hub_boxes(canvas, xy)
    if spec.heart:
        reserved.append(O.heart_box(canvas, xy, spec.heart))
    L = Labeller(fig, ax, countries, project, reserved, spec, trace=trace)
    L.select_cities()
    L.oceans(); L.antarctica()
    L.reserve_pin_zones(L.group('personal') + L.group('top'))
    L.city_labels(L.group('personal'))
    L.seas()
    L.countries_pass()
    L.city_labels(L.group('top'))
    L.states(countries)
    L.city_labels(L.group('rest'), reserved=False)
    L.city_dots()
    if snap: snap('5-type')
    footprints = list(L.footprints)
    parallel_labels, parallel_fps = parallels(ax, project, land, L.occupied_extents(), footprints)
    footprints += parallel_fps
    legend_data = reserved[0].transformed(ax.transData.inverted())
    gap = unary_union(footprints + [box(*legend_data.extents)]).buffer(.012 * inch)

    print('Linework', flush=True)
    water_lines(ax, land, footprints)
    O.rhumb_lines(ax, project, inch, gap)
    linework(ax, countries, lakes)
    lakes.geometry.boundary.difference(gap).plot(ax=ax, color=_mix(C.INK, C.PAPER, .5), linewidth=.15,
                                                 alpha=.95, zorder=7, aspect=None)
    sub = subdivision_lines(countries, spec.subdivision_lines, .002 * inch)
    if len(sub):
        sub.difference(gap).plot(ax=ax, color='#887c65', linewidth=.2, alpha=.5, zorder=4, aspect=None)
        ax.collections[-1].set_gid('layer-subdivisions')
    ax.set_xlim(left, right); ax.set_ylim(bottom, top); ax.set_aspect('auto')
    if snap: snap('6-linework')

    print('Ornaments', flush=True)
    O.draw_frame(canvas, xy)
    O.draw_title(canvas, spec)
    O.draw_compass(canvas)
    O.draw_hub_roses(canvas, xy)
    O.draw_legend(canvas, legend_c, spec)
    heart = O.draw_heart(canvas, xy, spec.heart) if spec.heart else None
    if snap: snap('7-finished')

    print('Saving', flush=True)
    png = out_dir / ('draft.png' if draft else 'map.png')
    fig.savefig(png, dpi=150 if draft else 300, facecolor=C.PAPER)
    im = Image.open(png).convert('RGB')
    im.resize((1800, round(im.height * 1800 / im.width)), Image.Resampling.LANCZOS).save(
        out_dir / 'preview.jpg', quality=90)
    if not draft:
        meta = {'Title': spec.title, 'Subject': f'Vintage travel map; {C.WIDTH} x {C.HEIGHT} in'}
        fig.savefig(out_dir / 'map.pdf', dpi=300, facecolor=C.PAPER, metadata=meta)
        fig.savefig(out_dir / 'map.svg', dpi=300, facecolor=C.PAPER, metadata={'Title': spec.title, 'Date': None})
    for name, t in L.traces.items():
        dropped = any(c['name'] == name and c.get('pin_only') for c in L.cities)
        patches = _draw_trace(ax, t, dropped)
        x, y = xy(*_lonlat(spec, L, name))
        fig.savefig(out_dir / f'trace-{name.lower().replace(" ", "-")}.png', dpi=600, facecolor=C.PAPER,
                    bbox_inches=Bbox.from_extents(x - .45, y - .3, x + .45, y + .3))
        for patch in patches:
            patch.remove()
    plt.close(fig)

    r = L.report
    report = dict(settings=str(spec.path), page_inches=[C.WIDTH, C.HEIGHT],
                  latitudes=[C.LAT_MIN, C.LAT_MAX], heart=heart, parallels=parallel_labels,
                  counts={k: len(v) for k, v in r.items() if k != 'omitted'},
                  labels={k: v for k, v in r.items() if k != 'omitted'}, omitted=r['omitted'],
                  coloring=dict(algorithm=coloring['algorithm'], edges=coloring['edges']),
                  seconds=round(time.time() - started))
    (out_dir / 'report.json').write_text(json.dumps(report, indent=2, ensure_ascii=False, default=str),
                                         encoding='utf-8')
    print('Placed', ', '.join(f'{n} {k}' for k, n in report['counts'].items()), flush=True)
    return report


def _stage_snapper(fig, out_dir, center):
    """Save the same small patch of the poster after each stage (for the docs)."""
    if not center:
        return None
    folder = Path(out_dir) / 'stages'
    folder.mkdir(parents=True, exist_ok=True)

    def snap(name):
        x, y = snap.xy(*center)
        fig.savefig(folder / f'{name}.png', dpi=300, facecolor=C.PAPER,
                    bbox_inches=Bbox.from_extents(x - 1.3, y - .85, x + 1.3, y + .85))
        print('  stage', name, flush=True)
    return snap


def _lonlat(spec, labeller, name):
    for c in labeller.cities:
        if c['name'] == name:
            return c['lon'], c['lat']
    raise KeyError(name)
