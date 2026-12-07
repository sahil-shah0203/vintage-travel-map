"""Page ornaments: degree frame, title block, compass rose, wind-rose hubs with rhumb
lines, the pin legend and the heart. Positions are page inches from the bottom left."""
import numpy as np
import geopandas as gpd
from shapely.geometry import LineString, box
from shapely.ops import unary_union
from matplotlib.patches import Circle, Polygon, PathPatch, Rectangle
from matplotlib.path import Path
from matplotlib.transforms import Bbox
from . import config as C
from .placement import MEDIUM, REGULAR, ITALIC

RULE = '#5f574a'
ROSE_DARK = '#6e604c'
ROSE_LIGHT = '#e3d6bb'
ROSE_LINE = '#7d705b'
FLOURISH = '#9b8e75'
HEART_COLOR = '#b04a3e'
HEART_WIDTH_MM = 1.2
HUBS = [(-37.0, 21.0), (-136.0, 6.0), (70.0, -12.0)]   # wind-rose hubs in open ocean (lon, lat)
LEGEND_SIZE = (4.3, 1.62)                               # inches


def spaced(text):
    """Atlas letter-spacing: 'We'll go' -> 'W E ’ L L   G O'."""
    words = text.replace("'", '’').upper().split()
    return '   '.join(' '.join(w) for w in words)


def compass_position():
    return C.WIDTH - 1.5675, C.HEIGHT - 1.0675, .46       # centre x, y and radius


def prepare_canvas(fig, ax, project):
    canvas = fig.add_axes([0, 0, 1, 1], label='ornaments', zorder=20)
    canvas.set_xlim(0, C.WIDTH); canvas.set_ylim(0, C.HEIGHT); canvas.set_axis_off()

    def xy(lon, lat):
        return tuple(fig.transFigure.inverted().transform(ax.transData.transform(project(lon, lat))) * [C.WIDTH, C.HEIGHT])
    return canvas, xy


def _deg(value, pos, neg):
    value = round(value)
    if value == 0: return '0°'
    if abs(value) == 180: return '180°'
    return f'{abs(value)}°{pos if value > 0 else neg}'


def draw_frame(canvas, xy):
    o, i, W, H = C.FRAME_OUTER, C.FRAME_INNER, C.WIDTH, C.HEIGHT
    canvas.add_patch(Rectangle((o, o), W - 2 * o, H - 2 * o, fill=False, edgecolor=RULE, lw=1.1,
                               joinstyle='miter', gid='frame-outer'))
    canvas.add_patch(Rectangle((i, i), W - 2 * i, H - 2 * i, fill=False, edgecolor=RULE, lw=.45,
                               joinstyle='miter', gid='frame-inner'))
    band = i - o
    tick = dict(color=RULE, lw=.35, solid_capstyle='butt')
    text = dict(fontproperties=REGULAR, fontsize=6.2, color=C.TEXT, ha='center', va='center')
    for lon in range(-160, 191, 10):
        x = xy(lon, 0)[0]
        if not i + .1 < x < W - i - .1: continue
        for y0, sign in [(i, -1), (H - i, 1)]:
            if lon % 30 == 0:
                canvas.text(x, y0 + sign * band / 2, _deg(lon if lon <= 180 else lon - 360, 'E', 'W'), **text)
            else:
                canvas.plot([x, x], [y0, y0 + sign * band * .4], **tick)
    for lat in range(-80, 81, 10):
        if not C.LAT_MIN < lat < C.LAT_MAX: continue
        y = xy(0, lat)[1]
        if y < i + .15: continue
        for x0, sign, rot in [(i, -1, 90), (W - i, 1, -90)]:
            if lat % 30 == 0:
                canvas.text(x0 + sign * band / 2, y, _deg(lat, 'N', 'S'), rotation=rot, rotation_mode='anchor', **text)
            else:
                canvas.plot([x0, x0 + sign * band * .4], [y, y], **tick)


def draw_title(canvas, spec):
    W, H = C.WIDTH, C.HEIGHT
    ty, qy, ny = H - .7875, H - 1.1225, H - 1.3875
    heading = canvas.text(W / 2, ty, spaced(spec.title), ha='center', va='center',
                          fontproperties=MEDIUM, fontsize=30, color=C.TEXT)
    if spec.quote:
        canvas.text(W / 2, qy, f'“{spec.quote.strip(chr(34))}”', ha='center', va='center',
                    fontproperties=ITALIC, fontsize=13.5, color=C.TEXT)
    line = ' · '.join(s for s in [spec.names, f'Est. {spec.established}' if spec.established else ''] if s)
    r = canvas.figure.canvas.get_renderer()
    tb = heading.get_window_extent(r).transformed(canvas.transData.inverted())
    for a, b in [(tb.x0 - 1.0, tb.x0 - .25), (tb.x1 + .25, tb.x1 + 1.0)]:
        canvas.plot([a, b], [ty, ty], color=FLOURISH, lw=.45)
    for x in (tb.x0 - 1.06, tb.x1 + 1.06):
        canvas.add_patch(Polygon([(x - .035, ty), (x, ty + .025), (x + .035, ty), (x, ty - .025)],
                                 facecolor=FLOURISH, edgecolor='none'))
    if line:
        names = canvas.text(W / 2, ny, spaced(line), ha='center', va='center', fontproperties=MEDIUM,
                            fontsize=8.5, color=C.TEXT)
        nb = names.get_window_extent(r).transformed(canvas.transData.inverted())
        for a, b in [(nb.x0 - .75, nb.x0 - .18), (nb.x1 + .18, nb.x1 + .75)]:
            canvas.plot([a, b], [ny, ny], color=FLOURISH, lw=.35)


def _point(canvas, cx, cy, ang, length, half_width, lw, zorder):
    """One two-tone compass point: a dark and a light half."""
    tip = np.array([cx, cy]) + length * np.array([np.cos(ang), np.sin(ang)])
    side = np.array([-np.sin(ang), np.cos(ang)]) * half_width
    for sign, color in [(1, ROSE_DARK), (-1, ROSE_LIGHT)]:
        canvas.add_patch(Polygon([tip, [cx, cy], np.array([cx, cy]) + sign * side], facecolor=color,
                                 edgecolor=ROSE_LINE, lw=lw, zorder=zorder))


def draw_compass(canvas):
    cx, cy, r = compass_position()
    canvas.add_patch(Circle((cx, cy), r * .80, fill=False, edgecolor=ROSE_LINE, lw=.55, zorder=20))
    canvas.add_patch(Circle((cx, cy), r * .74, fill=False, edgecolor=ROSE_LINE, lw=.3, zorder=20))
    for k in range(64):                                    # degree ring
        ang = k * 2 * np.pi / 64
        inner = r * (.74 if k % 2 == 0 else .77)
        canvas.plot([cx + inner * np.cos(ang), cx + r * .80 * np.cos(ang)],
                    [cy + inner * np.sin(ang), cy + r * .80 * np.sin(ang)], color=ROSE_LINE, lw=.3, zorder=20)
    # 16-point rose, drawn back to front: minor, intercardinal, cardinal.
    for k in range(8):
        _point(canvas, cx, cy, np.pi / 2 - (k + .5) * 2 * np.pi / 8, r * .52, r * .07, .25, 21)
    for k in range(4):
        _point(canvas, cx, cy, np.pi / 4 - k * np.pi / 2, r * .70, r * .10, .28, 22)
    for k in range(4):
        _point(canvas, cx, cy, np.pi / 2 - k * np.pi / 2, r, r * .13, .3, 23)
    canvas.add_patch(Circle((cx, cy), r * .06, facecolor=ROSE_LIGHT, edgecolor=ROSE_LINE, lw=.3, zorder=24))
    for letter, dx, dy, size in [('N', 0, 1.17, 9), ('E', 1.15, 0, 6.5), ('S', 0, -1.15, 6.5), ('W', -1.15, 0, 6.5)]:
        canvas.text(cx + dx * r, cy + dy * r, letter, ha='center', va='center', fontproperties=MEDIUM,
                    fontsize=size, color=C.TEXT, zorder=24)


def compass_box(canvas):
    cx, cy, r = compass_position()
    return Bbox.from_extents(cx - 1.3 * r, cy - 1.3 * r, cx + 1.3 * r, cy + 1.3 * r).transformed(canvas.transData)


def hub_boxes(canvas, xy):
    out = []
    for lon, lat in HUBS:
        x, y = xy(lon, lat)
        out.append(Bbox.from_extents(x - .17, y - .17, x + .17, y + .17).transformed(canvas.transData))
    return out


def draw_hub_roses(canvas, xy):
    for lon, lat in HUBS:
        x, y = xy(lon, lat)
        canvas.add_patch(Circle((x, y), .085, fill=False, edgecolor=ROSE_LINE, lw=.3, alpha=.7, zorder=20))
        for k in range(8):
            ang = np.pi / 2 - k * np.pi / 4
            rr = .15 if k % 2 == 0 else .095
            tip = np.array([x, y]) + rr * np.array([np.cos(ang), np.sin(ang)])
            side = np.array([-np.sin(ang), np.cos(ang)]) * rr * .16
            for sign, color in [(1, ROSE_DARK), (-1, ROSE_LIGHT)]:
                canvas.add_patch(Polygon([tip, [x, y], np.array([x, y]) + sign * side], facecolor=color,
                                         edgecolor=ROSE_LINE, lw=.2, alpha=.75, zorder=21))


def rhumb_lines(ax, project, inch, gap):
    """32 hairline rays from each hub, under the land and broken around all type."""
    lines = []
    for lon, lat in HUBS:
        cx, cy = project(lon, lat)
        for k in range(32):
            a = np.pi * 2 * k / 32
            start = .17 * inch
            ln = LineString([(cx + np.cos(a) * start, cy + np.sin(a) * start),
                             (cx + np.cos(a) * 30 * inch, cy + np.sin(a) * 30 * inch)])
            lines.append((ln, k % 4 == 0))
    for major in (False, True):
        geom = unary_union([l for l, m in lines if m == major]).difference(gap)
        gpd.GeoSeries([geom], crs=C.PROJ).plot(ax=ax, color=C.INK, linewidth=.32 if major else .2,
                                               alpha=.26 if major else .15, zorder=1.3, aspect=None)
        ax.collections[-1].set_gid('rhumb-lines-' + ('major' if major else 'minor'))


def legend_center(canvas, xy, ax, land, position):
    """Find a land-free spot for the legend in the southern ocean."""
    w, h = LEGEND_SIZE
    inv = ax.transData.inverted()
    if position == 'bottom-left':
        spots = [(C.FRAME_INNER + .45 + w / 2 + dx, lat) for dx in [0, .2, .4, .7, 1.0]
                 for lat in [-53, -51, -55, -49, -57]]
    else:
        spots = [(C.WIDTH / 2 + dx, lat) for dx in [0, .25, -.25, .5, -.5, .8, -.8, 1.2, -1.2]
                 for lat in [-52, -50, -54, -48, -56]]
    for cx, lat in spots:
        cy = xy(10.7, lat)[1]
        corners = [canvas.transData.transform(p) for p in [(cx - w / 2, cy - h / 2), (cx + w / 2, cy + h / 2)]]
        (x0, y0), (x1, y1) = [inv.transform(c) for c in corners]
        if not land.intersects(box(x0, y0, x1, y1).buffer((x1 - x0) * .03)):
            return cx, cy
    return spots[0][0], xy(10.7, spots[0][1])[1]


def legend_box(canvas, center):
    w, h = LEGEND_SIZE
    cx, cy = center
    return Bbox.from_extents(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2).transformed(canvas.transData)


def draw_legend(canvas, center, spec):
    cx, cy = center
    hy = cy + LEGEND_SIZE[1] / 2 - .16
    head = canvas.text(cx, hy, spaced(spec.legend_title), ha='center', va='center', fontproperties=MEDIUM,
                       fontsize=11, color=C.TEXT, zorder=25)
    hb = head.get_window_extent(canvas.figure.canvas.get_renderer()).transformed(canvas.transData.inverted())
    for a, b in [(hb.x0 - 1.1, hb.x0 - .2), (hb.x1 + .2, hb.x1 + 1.1)]:
        canvas.plot([a, b], [hy, hy], color=FLOURISH, lw=.4, zorder=25)
    for x in (hb.x0 - 1.15, hb.x1 + 1.15):
        canvas.add_patch(Polygon([(x - .03, hy), (x, hy + .02), (x + .03, hy), (x, hy - .02)],
                                 facecolor=FLOURISH, edgecolor='none', zorder=25))
    radius = 2.25 / 25.4                                     # 4.5 mm circles for map pins
    for col, (x, count) in enumerate([(cx - 1.85, len(spec.legend_rows)), (cx + .35, spec.legend_blank_rows)]):
        for i in range(count):
            y = hy - .38 - i * .33
            canvas.add_patch(Circle((x, y), radius=radius, facecolor='none', edgecolor=C.TEXT, lw=.7, zorder=25,
                                    gid=f'legend-circle-{i + 1 + 3 * col}'))
            if col == 0:
                canvas.text(x + .22, y, spec.legend_rows[i].upper(), va='center', fontproperties=MEDIUM,
                            fontsize=9.5, color=C.TEXT, zorder=25)
            else:
                canvas.plot([x + .22, x + 1.65], [y - .03, y - .03], color='#978a72', lw=.45, zorder=25)
    if spec.credit:
        canvas.text(cx, hy - .38 - 2 * .33 - .33, spec.credit, ha='center', va='center',
                    fontproperties=ITALIC, fontsize=6.5, color=C.TEXT, zorder=25)


def heart_box(canvas, xy, heart):
    x, y = xy(heart.lon, heart.lat)
    h = HEART_WIDTH_MM / 25.4 / 2 + .01
    return Bbox.from_extents(x - h, y - h, x + h, y + h).transformed(canvas.transData)


def draw_heart(canvas, xy, heart):
    hx, hy = xy(heart.lon, heart.lat)
    width = HEART_WIDTH_MM / 25.4
    vertices = np.array([(0, -.47), (-.5, -.05), (-.5, .25), (-.27, .36), (-.10, .43), (0, .23), (0, .18),
                         (0, .23), (.10, .43), (.27, .36), (.5, .25), (.5, -.05), (0, -.47), (0, -.47)])
    codes = [Path.MOVETO] + [Path.CURVE4] * 12 + [Path.CLOSEPOLY]
    ext = Path(vertices, codes).get_extents()
    vertices = (vertices - [(ext.x0 + ext.x1) / 2, (ext.y0 + ext.y1) / 2]) * width / ext.width + [hx, hy]
    canvas.add_patch(PathPatch(Path(vertices, codes), facecolor=HEART_COLOR, edgecolor='none', lw=0,
                               zorder=30, gid='heart'))
    return dict(lon_lat=[heart.lon, heart.lat], width_mm=HEART_WIDTH_MM, page_inches=[hx, hy])
