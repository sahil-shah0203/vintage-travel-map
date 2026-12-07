"""Atlas finishing: dashed principal parallels with names, and engraved coastal water lines."""
import numpy as np
import geopandas as gpd
from shapely.geometry import LineString, MultiPolygon
from shapely.ops import unary_union
from shapely.prepared import prep
from matplotlib.transforms import Bbox
from matplotlib.patches import Rectangle
from . import config as C
from .placement import ITALIC, label_footprint

PARALLEL = '#8b806b'
WATER_LINE = '#7d8b8c'
# name, latitude, candidate longitudes for the name (open water first)
PARALLELS = [
    ('A R C T I C   C I R C L E', 66.5622, [-4, -8, 0, -12, 3, -16]),
    ('T R O P I C   O F   C A N C E R', 23.4364, [-140, -128, -150, -45, -55, 140, 150, 160]),
    ('E Q U A T O R', 0.0, [-140, -125, -152, -110, -22, 62, 70, 90]),
    ('T R O P I C   O F   C A P R I C O R N', -23.4364, [-140, -130, -150, -95, 100, 62, 88, -5]),
]


def _per_inch(ax):
    a = ax.transData.inverted().transform((0, 0))
    b = ax.transData.inverted().transform((ax.figure.dpi, 0))
    return b[0] - a[0]


def parallels(ax, project, land, occupied, footprints):
    """Dashed principal parallels; each named once in open water, then broken around all type."""
    renderer = ax.figure.canvas.get_renderer()
    inch = _per_inch(ax)
    open_water = prep(land.buffer(.16 * inch))
    boxes = [Bbox.from_extents(b) for b in occupied]
    placed, new_fps = [], []
    for name, lat, lons in PARALLELS:
        artist = ax.text(0, 0, name, ha='center', va='bottom', fontproperties=ITALIC, fontsize=5.6,
                         color=C.OCEAN, zorder=12)
        for lon in lons:
            x, y = project(lon, lat)
            artist.set_position((x, y + .025 * inch))
            fp, bbox = label_footprint(artist, renderer, ax)
            if open_water.intersects(fp) or any(bbox.overlaps(b) for b in boxes):
                continue
            artist.set_gid('parallel-label-' + name.replace(' ', ''))
            boxes.append(bbox); new_fps.append(fp)
            placed.append(dict(name=name.replace('   ', ' ').replace(' ', ''), lon=lon, lat=lat,
                               bbox_pixels=bbox.extents.tolist()))
            break
        else:
            artist.remove()
    gap = unary_union(footprints + new_fps)
    xl, _ = project(C.LON_W + 1e-6, 0); xr, _ = project(C.LON_E - 1e-6, 0)
    for name, lat, _ in PARALLELS:
        y = project(0, lat)[1]
        line = LineString([(xl, y), (xr, y)]).difference(gap)
        gpd.GeoSeries([line], crs=C.PROJ).plot(ax=ax, color=PARALLEL, linewidth=.28, alpha=.50,
                                             linestyle=(0, (6, 4)), zorder=4.6, aspect=None)
        ax.collections[-1].set_gid('parallel-' + name.replace(' ', ''))
    return placed, new_fps


def water_lines(ax, land, footprints):
    """Four fine engraved hairlines following every coast, fading quickly outward."""
    inch = _per_inch(ax)
    parts = land.geoms if land.geom_type == 'MultiPolygon' else [land]
    # Specks smaller than ~1 mm get no rings; they would read as targets.
    keep = MultiPolygon([p for p in parts if p.area > (.04 * inch) ** 2]).simplify(.003 * inch)
    gap = unary_union(footprints).buffer(.01 * inch)
    frame = Rectangle((C.FRAME_INNER / C.WIDTH, C.FRAME_INNER / C.HEIGHT), 1 - 2 * C.FRAME_INNER / C.WIDTH,
                      1 - 2 * C.FRAME_INNER / C.HEIGHT, transform=ax.figure.transFigure, fill=False)
    for i, (dist, alpha) in enumerate([(d, .40 * (1 - k / 4.5)) for k, d in enumerate([.025, .055, .09, .13])]):
        ring = keep.buffer(dist * inch, resolution=8).simplify(.002 * inch).boundary.difference(gap)
        gpd.GeoSeries([ring], crs=C.PROJ).plot(ax=ax, color=WATER_LINE, linewidth=.22, alpha=alpha,
                                             zorder=1.5, aspect=None)
        col = ax.collections[-1]
        col.set_gid(f'coastal-water-line-{i + 1}')
        # Rings may run past the map's top/bottom edge, but never past the neatline.
        col.set_clip_box(None)
        col.set_clip_path(frame)
