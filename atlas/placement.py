"""Shared label-placement primitives.

Every label is measured as a *footprint*: its rendered text box, padded a little and
rotated with the text, in map coordinates. A collision list of pixel boxes (the
`Placer`) records everything already on the page; a candidate is accepted only if its
box is free and its footprint satisfies whatever geometry rule the caller has (fully
inside a country, fully in open water, ...).
"""
import numpy as np
from shapely.geometry import Point, LineString, Polygon, box
from shapely.ops import nearest_points
from shapely.prepared import prep
from shapely.affinity import translate
from matplotlib.font_manager import FontProperties
from matplotlib.transforms import Bbox, Affine2D
from . import config as C

REGULAR = FontProperties(fname=str(C.FONTS / 'EBGaramond-Regular.ttf'))
MEDIUM = FontProperties(fname=str(C.FONTS / 'EBGaramond-Medium.ttf'))
ITALIC = FontProperties(fname=str(C.FONTS / 'EBGaramond-Italic.ttf'))
LEADER = '#8b806b'


def label_footprint(artist, renderer, ax, angle=0):
    """(footprint polygon in data units, axis-aligned collision box in pixels) for a text artist."""
    artist.set_rotation(0)
    bbox = artist.get_window_extent(renderer).expanded(1.07, 1.22)
    corners = np.array([[bbox.x0, bbox.y0], [bbox.x1, bbox.y0], [bbox.x1, bbox.y1], [bbox.x0, bbox.y1]])
    center = ax.transData.transform(artist.get_position())
    corners = Affine2D().rotate_deg_around(*center, angle).transform(corners)
    artist.set_rotation(angle)
    poly = Polygon(ax.transData.inverted().transform(corners))
    collision = Bbox.from_extents(corners[:, 0].min(), corners[:, 1].min(), corners[:, 0].max(), corners[:, 1].max())
    return poly, collision


class Placer:
    """Collision bookkeeping in pixel space, plus offshore callouts with hairline leaders."""

    def __init__(self, fig, ax, reserved, land):
        self.fig, self.ax = fig, ax
        self.renderer = fig.canvas.get_renderer()
        self.boxes = list(reserved)
        self.land = land
        self.water = prep(land.buffer(15000))
        self.leaders = []
        self.px = fig.dpi                       # pixels per inch
        margin = (C.FRAME_INNER + .06) * self.px
        self.page = Bbox.from_extents(margin, margin, C.WIDTH * self.px - margin, C.HEIGHT * self.px - margin)

    def free(self, bbox):
        return (self.page.contains(bbox.x0, bbox.y0) and self.page.contains(bbox.x1, bbox.y1)
                and not any(bbox.overlaps(b) for b in self.boxes))

    def claim(self, bbox):
        self.boxes.append(bbox)

    def _data_per_px(self):
        a = self.ax.transData.inverted().transform((0, 0))
        b = self.ax.transData.inverted().transform((1, 0))
        return b[0] - a[0]

    def callout(self, geom, text, sizes, color, props, gid, max_dist=.60):
        """Put text in open water near geom, with a hairline leader to it."""
        ax = self.ax
        biggest = max(geom.geoms, key=lambda p: p.area) if geom.geom_type == 'MultiPolygon' else geom
        target = biggest.representative_point()
        tpx = ax.transData.transform((target.x, target.y))
        artist = ax.text(0, 0, text, ha='center', va='center', fontproperties=props, color=color,
                         linespacing=1.0, zorder=12)
        origin = ax.transData.transform((0, 0))
        inv = ax.transData.inverted()
        for size in sizes:
            artist.set_fontsize(size)
            artist.set_position((0, 0))
            base, bb = label_footprint(artist, self.renderer, ax, 0)
            half_w = bb.width / 2
            for dist in [d for d in [.10, .16, .24, .33, .45, .60] if d <= max_dist]:
                for k in range(24):
                    ang = np.pi * 2 * k / 24
                    # Horizontal offsets also clear half the label's own width.
                    cx = tpx[0] + np.cos(ang) * (dist * self.px + half_w * abs(np.cos(ang)))
                    cy = tpx[1] + np.sin(ang) * (dist * self.px + bb.height / 2 * abs(np.sin(ang)))
                    dx, dy = cx - origin[0], cy - origin[1]
                    bbox = Bbox.from_bounds(bb.x0 + dx, bb.y0 + dy, bb.width, bb.height)
                    pad = .02 * self.px
                    if not self.free(Bbox.from_extents(bbox.x0 - pad, bbox.y0 - pad, bbox.x1 + pad, bbox.y1 + pad)):
                        continue
                    x, y = inv.transform((cx, cy))
                    fp = translate(base, xoff=x, yoff=y)
                    if self.water.intersects(fp):
                        continue
                    start = nearest_points(fp.boundary, target)[0]
                    leader = LineString([(start.x, start.y), (target.x, target.y)])
                    lp = LineString([ax.transData.transform(c) for c in leader.coords])
                    if any(lp.intersects(box(*b.extents)) for b in self.boxes):
                        continue
                    if any(lp.intersects(l) for l in self.leaders):
                        continue
                    # The leader may cross at most ~0.05 inch of some other land.
                    over = leader.intersection(self.land).length - leader.intersection(geom.buffer(1000)).length
                    if over / self._data_per_px() > .05 * self.px:
                        continue
                    artist.set_position((x, y)); artist.set_gid(gid)
                    ax.plot([start.x, target.x], [start.y, target.y], color=LEADER, lw=.25, zorder=10)
                    self.claim(bbox); self.leaders.append(lp)
                    return dict(text=text, fontsize=size, position=[float(x), float(y)]), fp
        artist.remove()
        return None, None
