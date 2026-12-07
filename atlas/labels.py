"""Type placement: one size per feature class, pin-aware cities.

Order (each pass avoids everything placed before it):
  reserved ornaments -> oceans -> Antarctica -> pin zones -> your places -> seas
  -> countries -> top travel cities -> subdivision codes -> remaining cities -> dots

Rules that make it look like an atlas and not a word cloud:
  * one type size per class; a name that doesn't fit is abbreviated at the *same* size
    or left off, never shrunk;
  * country names must sit fully inside their country (or beside an island);
  * every city keeps a free square around its dot for a 1/8 inch map pin;
  * a city name is scored in 16 positions around its dot and the best one wins.
"""
import numpy as np
import shapely
import geopandas as gpd
from matplotlib import patheffects
from matplotlib.transforms import Bbox
from shapely.geometry import Point, box
from shapely.ops import unary_union, nearest_points, polylabel
from shapely.prepared import prep
from shapely.affinity import translate
from . import config as C
from . import catalog as K
from .geography import subdivisions
from .placement import Placer, label_footprint, REGULAR, MEDIUM, ITALIC, LEADER

# ---- type scale (points) --------------------------------------------------------------
OCEAN_SIZE = 11.0
SEA_SIZE = 6.0
MAJOR_SIZE = 9.0
COUNTRY_SIZE = 4.8
STATE_SIZE = 4.5
CITY_SIZE = 5.0
STATE_TEXT = '#7a6e5a'
CITY_TEXT = C.TEXT

LABEL_GAP_PT = 3.2           # dot centre -> start of its name
PIN_ZONE_PT = 1.6            # half-size of the square around each dot that other text avoids
MIN_CITY_SPACING_IN = 0.18   # between any two travel-city dots: room for a 1/8 inch pin each
TOP_TRAVEL = 45              # these travel cities are named before subdivision codes
HALO = [patheffects.withStroke(linewidth=1.5, foreground=C.PAPER, alpha=.75)]
PIN_DOT = dict(markersize=1.5, color=CITY_TEXT, alpha=.45)
DIRECTIONS = [(1, 0, 'left', 'center'), (-1, 0, 'right', 'center'), (0, 1, 'center', 'bottom'),
              (0, -1, 'center', 'top'), (.75, .75, 'left', 'bottom'), (-.75, .75, 'right', 'bottom'),
              (.75, -.75, 'left', 'top'), (-.75, -.75, 'right', 'top')]


class Labeller:
    def __init__(self, fig, ax, countries, project, reserved_boxes, spec, trace=()):
        self.fig, self.ax, self.project, self.spec = fig, ax, project, spec
        self.countries = countries
        self.land = unary_union(list(countries.geometry))
        self.placer = Placer(fig, ax, reserved_boxes, self.land)
        self.renderer = fig.canvas.get_renderer()
        self.pt = fig.dpi / 72                      # pixels per point
        a = ax.transData.inverted().transform((0, 0)); b = ax.transData.inverted().transform((fig.dpi, 0))
        self.inch = b[0] - a[0]                     # data units per inch
        self.footprints = []
        self.skip = K.SKIP | set(spec.hide_names_in)
        self.trace = set(trace)
        self.traces = {}
        self._preferred = None
        lines = unary_union([g.boundary for g in countries.geometry]).simplify(.001 * self.inch)
        self._lines_raw, self._lines = lines, prep(lines)
        self.report = dict(countries=[], cities=[], seas=[], states=[], oceans=[], omitted={})

    # ---- helpers -------------------------------------------------------------------------
    def _omit(self, kind, what):
        self.report['omitted'].setdefault(kind, []).append(what)

    def _free(self, bbox):
        return self.placer.free(bbox)

    def _claim(self, bbox, fp):
        self.placer.claim(bbox); self.footprints.append(fp)

    def _text(self, s, size, props, color):
        return self.ax.text(0, 0, s, fontproperties=props, fontsize=size, color=color, ha='center',
                            va='center', rotation_mode='anchor', linespacing=1.15, zorder=12)

    def _fixed(self, artist, positions, angle, avoid_land=None):
        """Try fixed data positions; keep the first whose footprint is free."""
        for x, y in positions:
            artist.set_position((x, y))
            fp, bbox = label_footprint(artist, self.renderer, self.ax, angle)
            if not self._free(bbox) or (avoid_land is not None and avoid_land.intersects(fp)):
                continue
            self._claim(bbox, fp)
            return bbox
        return None

    def _country_at(self, lon, lat):
        pt = Point(*self.project(lon, lat))
        d = self.countries.geometry.distance(pt)
        return self.countries.ADM0_A3.loc[d.idxmin()] if d.min() < .05 * self.inch else None

    def inside(self, geom, variants, color, props, gid, clearance, grid=28):
        """First text variant whose footprint fits fully inside geom without collisions.

        variants: [(text, [sizes], [angles]), ...] tried in order. Candidate points are a
        grid over the shape, nearest the pole of inaccessibility first."""
        ax = self.ax
        allowed_geom = geom.buffer(-clearance)
        if allowed_geom.is_empty:
            return None, None
        allowed = prep(allowed_geom)
        parts = [p for p in (allowed_geom.geoms if hasattr(allowed_geom, 'geoms') else [allowed_geom])
                 if p.geom_type == 'Polygon']
        if not parts:
            return None, None
        biggest = max(parts, key=lambda p: p.area)
        gx0, gy0, gx1, gy1 = biggest.bounds
        try:
            c = polylabel(biggest, tolerance=max(gx1 - gx0, gy1 - gy0) / 50)
        except Exception:
            c = biggest.representative_point()
        xs, ys = np.meshgrid(np.linspace(gx0, gx1, grid)[1:-1], np.linspace(gy0, gy1, grid)[1:-1])
        xs, ys = xs.ravel(), ys.ravel()
        ok = shapely.contains_xy(biggest, xs, ys)
        pts = (([self._preferred] if self._preferred else []) + [(c.x, c.y)]
               + sorted(zip(xs[ok], ys[ok]), key=lambda p: (p[0] - c.x) ** 2 + (p[1] - c.y) ** 2))
        artist = ax.text(0, 0, '', ha='center', va='center', fontproperties=props, color=color,
                         linespacing=1.0, rotation_mode='anchor', zorder=12)
        origin = ax.transData.transform((0, 0))
        for text, sizes, angles in variants:
            artist.set_text(text)
            for size in sizes:
                artist.set_fontsize(size)
                for angle in angles:
                    artist.set_position((0, 0))
                    base, bb = label_footprint(artist, self.renderer, ax, angle)
                    fx0, fy0, fx1, fy1 = base.bounds
                    if fx1 - fx0 > gx1 - gx0 or fy1 - fy0 > gy1 - gy0:
                        continue                      # cannot possibly fit: skip the search
                    for x, y in pts:
                        fp = translate(base, xoff=x, yoff=y)
                        if not allowed.covers(fp):
                            continue
                        dx, dy = ax.transData.transform((x, y)) - origin
                        bbox = Bbox.from_bounds(bb.x0 + dx, bb.y0 + dy, bb.width, bb.height)
                        if not self._free(bbox):
                            continue
                        artist.set_position((x, y)); artist.set_gid(gid)
                        self.placer.claim(bbox)
                        return dict(text=text, fontsize=size, rotation=angle,
                                    position=[float(x), float(y)]), fp
        artist.remove()
        return None, None

    # ---- city selection and pin zones ---------------------------------------------------
    def select_cities(self):
        spec = self.spec
        chosen = []

        def inches(lon, lat):
            return np.array(self.project(lon, lat), dtype=float) / self.inch

        personal = ([spec.heart] if spec.heart else []) + list(spec.places)
        for i, p in enumerate(personal):
            heart = spec.heart is not None and i == 0
            chosen.append(dict(name=p.name, lon=p.lon, lat=p.lat, personal=True, heart=heart,
                               xy_in=inches(p.lon, p.lat),
                               pin_only=(not p.label) or self._country_at(p.lon, p.lat) in spec.hide_names_in))
        travel = ([(p.name, p.lon, p.lat) for p in spec.extra_cities]
                  + (K.TRAVEL if spec.travel_cities else []))
        exclude = set(spec.exclude_cities) | {c['name'] for c in chosen}
        dropped = []
        for name, lon, lat in travel:
            if name in exclude:
                continue
            if self._country_at(lon, lat) in spec.hide_names_in:
                self._omit('cities_in_hidden_country', name); continue
            p = inches(lon, lat)
            if any(np.hypot(*(p - c['xy_in'])) < MIN_CITY_SPACING_IN for c in chosen):
                dropped.append(name); continue
            chosen.append(dict(name=name, lon=lon, lat=lat, personal=False, xy_in=p,
                               top=sum(not c['personal'] for c in chosen) < TOP_TRAVEL))
        self.cities = chosen
        self.report['omitted']['cities_too_close'] = dropped
        return chosen

    def pin_zone(self, lon, lat):
        px, py = self.ax.transData.transform(self.project(lon, lat))
        h = PIN_ZONE_PT * self.pt
        return Bbox.from_extents(px - h, py - h, px + h, py + h)

    def reserve_pin_zones(self, group):
        for c in group:
            self.placer.claim(self.pin_zone(c['lon'], c['lat']))

    def _release(self, zone):
        self.placer.boxes = [b for b in self.placer.boxes if not np.allclose(b.extents, zone.extents)]

    def group(self, kind):
        if kind == 'personal':
            return [c for c in self.cities if c['personal']]
        if kind == 'top':
            return [c for c in self.cities if not c['personal'] and c.get('top')]
        return [c for c in self.cities if not c['personal'] and not c.get('top')]

    # ---- oceans, seas, Antarctica -------------------------------------------------------
    def oceans(self):
        land_clear = prep(self.land.buffer(.06 * self.inch))
        for text, cands in K.OCEANS:
            a = self._text(text, OCEAN_SIZE, ITALIC, C.OCEAN)
            a.set_linespacing(1.55)
            if self._fixed(a, [self.project(*c) for c in cands], 0, land_clear) is None:
                a.remove(); self._omit('oceans', text.replace('\n', ' ')); continue
            a.set_gid('ocean-' + text.replace(' ', '').replace('\n', '-'))
            self.report['oceans'].append(text.replace('   ', '_').replace(' ', '').replace('_', ' ').replace('\n', ' '))

    def antarctica(self):
        ata = self.countries[self.countries.ADM0_A3 == 'ATA']
        if ata.empty:
            return
        (xl, xr), (yb, yt) = self.ax.get_xlim(), self.ax.get_ylim()
        geom = ata.geometry.iloc[0].intersection(box(xl, yb, xr, yt))
        _, fp = self.inside(geom, [('A N T A R C T I C A', [8.5], [0])], '#8f8676',
                            REGULAR, 'label-antarctica', clearance=.04 * self.inch, grid=60)
        if fp is not None:
            self.footprints.append(fp)

    def seas(self):
        land_clear = prep(self.land.buffer(.008 * self.inch))
        steps = [(dx, dy) for r in (0, .06, .12, .18, .26) for dx, dy in
                 ([(0, 0)] if r == 0 else [(r, 0), (-r, 0), (0, r * .7), (0, -r * .7), (r, r * .7),
                                           (-r, -r * .7), (r, -r * .7), (-r, r * .7)])]
        for name, lon, lat, rot in K.SEAS:
            a = self._text(name, SEA_SIZE, ITALIC, C.OCEAN)
            placed = False
            for alon, alat in [(lon, lat)] + K.SEA_ALTERNATES.get(name, []):
                x0, y0 = self.project(alon, alat)
                for dx, dy in steps:
                    a.set_position((x0 + dx * self.inch, y0 + dy * self.inch))
                    fp, bb = label_footprint(a, self.renderer, self.ax, rot)
                    if self._free(bb) and not land_clear.intersects(fp):
                        self._claim(bb, fp); placed = True; break
                if placed:
                    break
            if not placed:
                a.remove(); self._omit('seas', name); continue
            a.set_gid('sea-' + name.replace(' ', '-'))
            self.report['seas'].append(name)

    # ---- countries ----------------------------------------------------------------------
    def _name(self, row):
        return K.NAMES.get(row.ADM0_A3, (row.NAME_EN if isinstance(row.NAME_EN, str) else row.NAME).upper())

    @staticmethod
    def _two_lines(name):
        words = name.split()
        if len(words) < 2:
            return None
        best = min(range(1, len(words)), key=lambda k: abs(len(' '.join(words[:k])) - len(' '.join(words[k:]))))
        return ' '.join(words[:best]) + '\n' + ' '.join(words[best:])

    def countries_pass(self):
        rows = self.countries.copy()
        rows['area'] = rows.geometry.area
        rows['major'] = rows.ADM0_A3.isin(K.MAJOR)
        rows = rows[~rows.ADM0_A3.isin(self.skip)].sort_values(['major', 'area'], ascending=[False, False])
        angles = [0, 90, 75, 60, 45, 30, 15, -15, -30, -45, -60, -75]
        for row in rows.itertuples():
            code, name = row.ADM0_A3, self._name(row)
            gid = 'label-' + code
            two = self._two_lines(name)
            if row.major:
                # Big countries: letter-spaced capitals, horizontal first, gently rotated if needed.
                # thin spaces between letters, a wider en space between words
                spaced = ' '.join(name).replace('   ', '   ')
                two_sp = None if two is None else '\n'.join(
                    ' '.join(w).replace('   ', '   ') for w in two.split('\n'))
                variants = [(spaced, [MAJOR_SIZE], [0])]
                if two_sp: variants.append((two_sp, [MAJOR_SIZE], [0]))
                variants.append((spaced, [MAJOR_SIZE], [15, -15, 30, -30, 90, 75, -75, 60, -60]))
                if two_sp: variants.append((two_sp, [MAJOR_SIZE], [15, -15, 30, -30]))
                variants.append((name, [COUNTRY_SIZE], [0, 90, 75, -75, 45, -45]))
            else:
                variants = [(name, [COUNTRY_SIZE], [0])]
                if two: variants.append((two, [COUNTRY_SIZE], [0]))
                variants.append((name, [COUNTRY_SIZE], angles[1:]))
                if two: variants.append((two, [COUNTRY_SIZE], angles[1:]))
                if code in K.ABBR: variants.append((K.ABBR[code], [COUNTRY_SIZE], [0, 90, 45, -45, 30, -30]))
            if code in K.FIXED_WATER:
                text, spots = K.FIXED_WATER[code]
                a = self._text(text, COUNTRY_SIZE, MEDIUM, C.TEXT)
                a.set_linespacing(1.0)
                if self._fixed(a, [self.project(*sp) for sp in spots], 0,
                               prep(self.land.buffer(.005 * self.inch))) is not None:
                    a.set_gid(gid)
                    self.report['countries'].append(dict(code=code, text=text, placement='open water'))
                    continue
                a.remove()
            self._preferred = self.project(*K.PREFERRED[code]) if code in K.PREFERRED else None
            label, fp = self.inside(row.geometry, variants, C.TEXT, MEDIUM, gid,
                                    clearance=.006 * self.inch, grid=30)
            self._preferred = None
            how = 'inside'
            if label is None and not row.major:
                label, fp = self.adjacent(row.geometry, [name] + ([K.ABBR[code]] if code in K.ABBR else []),
                                          [COUNTRY_SIZE], C.TEXT, MEDIUM, gid)
                how = 'beside'
            if label is None:
                self._omit('countries', code); continue
            self.footprints.append(fp)
            label.update(code=code, placement=how)
            self.report['countries'].append(label)

    def adjacent(self, geom, texts, sizes, color, props, gid, max_gap_in=.05):
        """Text right beside a small country or island: no leader, not over other land."""
        ax = self.ax
        biggest = max(geom.geoms, key=lambda p: p.area) if geom.geom_type == 'MultiPolygon' else geom
        others = prep(self.land.difference(geom.buffer(.004 * self.inch)).buffer(.012 * self.inch))
        near = prep(geom.buffer(max_gap_in * self.inch))
        own = geom.buffer(.004 * self.inch)
        c = biggest.representative_point()
        artist = self._text('', 6, props, color)
        for text in texts:
            artist.set_text(text)
            for size in sizes:
                artist.set_fontsize(size)
                artist.set_position((0, 0))
                base, bb = label_footprint(artist, self.renderer, ax, 0)
                origin = ax.transData.transform((0, 0))
                best = None
                for k in range(16):
                    ang = np.pi * 2 * k / 16
                    for step in np.arange(0, .45, .012):
                        x = c.x + np.cos(ang) * step * self.inch
                        y = c.y + np.sin(ang) * step * self.inch
                        fp = translate(base, xoff=x, yoff=y)
                        if others.intersects(fp):
                            continue
                        if not near.intersects(fp):
                            break
                        if own.intersection(fp).area > .30 * fp.area:
                            continue          # mostly on its own coast: keep moving out
                        dx, dy = ax.transData.transform((x, y)) - origin
                        bbox = Bbox.from_bounds(bb.x0 + dx, bb.y0 + dy, bb.width, bb.height)
                        if not self._free(bbox):
                            continue
                        if best is None or step < best[0]:
                            best = (step, x, y, fp, bbox)
                        break
                if best:
                    _, x, y, fp, bbox = best
                    artist.set_position((x, y)); artist.set_gid(gid)
                    self.placer.claim(bbox)
                    return dict(text=text, fontsize=size, rotation=0, position=[float(x), float(y)]), fp
        artist.remove()
        return None, None

    # ---- cities -------------------------------------------------------------------------
    def city_labels(self, group, reserved=True):
        """Name each city beside its dot.

        Each of 16 candidate positions (8 directions x 2 distances) is scored:
          6 x share of the name on a *foreign* country
          + 1   if it straddles a coastline
          + 4   if it sits nearer another city's dot than its own (ambiguous)
          + 1.2 if the letters cross a border or coast
          + small nudges preferring right-of-dot, then left, then the closer ring.
        With city_style 'dots', a city whose best spot still crosses a line keeps only a
        faint pin dot. reserved=False: the city's pin zone must still be free.
        """
        ax = self.ax
        style = self.spec.city_style
        unlabelled = set(self.report['omitted'].get('countries', []))
        for c in group:
            personal = c['personal']
            if c.get('pin_only'):
                c['placed'] = True
                self.report['cities'].append(dict(name=c['name'], personal=personal, placement='pin dot'))
                continue
            if not personal and unlabelled and self._country_at(c['lon'], c['lat']) in unlabelled:
                c['placed'] = False
                self._release(self.pin_zone(c['lon'], c['lat']))
                self._omit('cities_in_unlabelled_country', c['name'])
                continue
            x, y = self.project(c['lon'], c['lat'])
            px, py = ax.transData.transform((x, y))
            own = self.pin_zone(c['lon'], c['lat'])
            if reserved:
                self._release(own)          # free this city's own zone while naming it
            elif not self._free(own):
                c['placed'] = False
                self._omit('cities_no_room', c['name'])
                continue
            artist = self._text(c['name'], CITY_SIZE, ITALIC, CITY_TEXT)
            pt = Point(x, y)
            local_land = self.land.intersection(pt.buffer(.7 * self.inch).envelope)
            dist_c = self.countries.geometry.distance(pt)
            own_land = self.countries.geometry.loc[dist_c.idxmin()] if dist_c.min() < .05 * self.inch else None
            foreign = local_land.difference(own_land.buffer(.003 * self.inch)) if own_land is not None else local_land
            local_prep = prep(local_land)
            local_water = prep(local_land.buffer(.006 * self.inch))
            others = [Point(*self.project(o['lon'], o['lat'])) for o in self.cities
                      if o is not c and abs(o['lon'] - c['lon']) < 12 and abs(o['lat'] - c['lat']) < 8]
            inv = ax.transData.inverted()
            best, trace = None, []
            for di, dist in enumerate((LABEL_GAP_PT, LABEL_GAP_PT + 2.0)):
                for k, (ux, uy, ha, va) in enumerate(DIRECTIONS):
                    artist.set_ha(ha); artist.set_va(va)
                    artist.set_position(inv.transform((px + ux * dist * self.pt, py + uy * dist * self.pt)))
                    fp, bbox = label_footprint(artist, self.renderer, ax)
                    if not self._free(bbox):
                        trace.append((fp, 'blocked', None)); continue
                    foreign_frac = foreign.intersection(fp).area / fp.area
                    straddle = not (local_prep.covers(fp) or not local_water.intersects(fp))
                    own_d = fp.distance(pt)
                    ambiguous = min([fp.distance(o) for o in others], default=1e18) < own_d + .03 * self.inch
                    core = fp.buffer(-.011 * self.inch)          # roughly the letters, not the padded box
                    crosses = (not core.is_empty and self._lines.intersects(core)
                               and (straddle or self._lines_raw.intersection(core).length > .004 * self.inch))
                    score = (6 * foreign_frac + (1.0 if straddle else 0) + (4.0 if ambiguous else 0)
                             + (1.2 if crosses else 0) + .6 * di + .04 * k + (.15 if k >= 2 else 0))
                    trace.append((fp, 'crosses a line' if crosses else 'clear', score))
                    if best is None or score < best[0]:
                        best = (score, fp, bbox, artist.get_position(), ha, va, foreign_frac, crosses)
            if c['name'] in self.trace:
                self.traces[c['name']] = dict(point=(x, y), candidates=trace,
                                              best=None if best is None else best[1])
            acceptable = best is not None and (personal or best[6] < .35)
            if acceptable and style == 'dots' and best[7]:
                artist.remove()
                c['placed'] = True; c['pin_only'] = True
                self.placer.claim(own)
                self.report['cities'].append(dict(name=c['name'], personal=personal, placement='pin dot'))
                continue
            placed, how = None, 'beside'
            if acceptable:
                _, fp, bbox, pos, ha, va, _, _ = best
                artist.set_ha(ha); artist.set_va(va); artist.set_position(pos)
                self._claim(bbox, fp); artist.set_gid('city-' + c['name'])
                placed = fp
            elif personal or c.get('top'):
                got = self._leader_label(artist, x, y, px, py,
                                         dists=(9, 12, 16, 21, 27, 34) if personal else (9, 12, 16, 21))
                if got is not None:
                    placed, how = got[0], 'leader'
            if placed is not None and style == 'halo':
                artist.set_path_effects(HALO)
            if placed is not None or (personal and reserved):
                self.placer.claim(own)
            if placed is None:
                artist.remove()
                c['placed'] = False
                self._omit('cities_no_room', c['name'])
                continue
            c['placed'] = True
            self.report['cities'].append(dict(name=c['name'], personal=personal, placement=how))

    def _leader_label(self, artist, x, y, px, py, gap_pt=2.2, dists=(9, 12, 16, 21, 27, 34)):
        """Last resort: the name a little further out, with a hairline leader to the dot."""
        ax = self.ax
        inv = ax.transData.inverted()
        artist.set_ha('center'); artist.set_va('center')
        for dist in dists:
            for k in range(24):
                a = np.pi * 2 * k / 24
                artist.set_position(inv.transform((px + np.cos(a) * dist * self.pt * 1.3,
                                                   py + np.sin(a) * dist * self.pt)))
                fp, bbox = label_footprint(artist, self.renderer, ax)
                if not self._free(bbox):
                    continue
                start = nearest_points(fp.boundary, Point(x, y))[0]
                vx, vy = start.x - x, start.y - y
                n = np.hypot(vx, vy)
                if n == 0:
                    continue
                gap = gap_pt * self.pt * (self.inch / self.fig.dpi)   # stop just short of the dot
                ax.plot([start.x, x + vx / n * gap], [start.y, y + vy / n * gap], color=LEADER, lw=.22, zorder=11)
                self._claim(bbox, fp)
                artist.set_gid('city-leader-label')
                return fp, bbox
        return None

    def city_dots(self):
        for c in self.cities:
            if not c.get('placed') or c.get('heart'):
                continue          # the heart marks its own city
            style = PIN_DOT if c.get('pin_only') else dict(markersize=1.7, color=CITY_TEXT)
            self.ax.plot(*self.project(c['lon'], c['lat']), marker='o', markeredgewidth=0,
                         zorder=14, gid='dot-' + c['name'], **style)

    # ---- subdivisions -------------------------------------------------------------------
    def states(self, countries):
        codes = self.spec.subdivision_labels
        if not codes:
            return
        states = subdivisions(codes)
        states = states[~states.name.isin(K.SUBDIVISION_SKIP)].copy()
        states['area'] = states.geometry.area
        shapes = {r.ADM0_A3: r.geometry for r in countries.itertuples()}
        column_codes, skip_small = set(self.spec.us_offshore_column), set(self.spec.us_skip_small)
        deferred, column = [], []
        for row in states.sort_values('area', ascending=False).itertuples():
            geom = row.geometry.intersection(shapes[row.adm0_a3]) if row.adm0_a3 in shapes else row.geometry
            if geom.is_empty:
                continue
            code = K.SUBDIVISION_ABBR.get(row.name) or (row.postal if isinstance(row.postal, str) else None)
            if not code:
                continue
            gid = 'state-' + row.adm0_a3 + '-' + code
            label, fp = self.inside(geom, [(code, [STATE_SIZE], [0])], STATE_TEXT, REGULAR, gid,
                                    clearance=.002 * self.inch, grid=40)
            if label is None and row.adm0_a3 == 'USA' and code in skip_small:
                self._omit('subdivisions', code); continue
            if label is None and row.adm0_a3 == 'USA' and code in column_codes:
                column.append((geom, code, gid)); continue
            if label is None:
                deferred.append((row, geom, code, gid)); continue
            self.footprints.append(fp)
            self.report['states'].append(dict(code=code, country=row.adm0_a3, placement='inside'))
        self._state_column(column)
        for row, geom, code, gid in deferred:
            label, fp = self.placer.callout(geom, code, [STATE_SIZE], STATE_TEXT, REGULAR, gid, max_dist=.40)
            if label is None:
                c = geom.representative_point()
                px, py = self.ax.transData.transform((c.x, c.y))
                art = self._text(code, STATE_SIZE, REGULAR, STATE_TEXT)
                got = self._leader_label(art, c.x, c.y, px, py, gap_pt=0, dists=(8, 11, 15, 20))
                if got is None:
                    art.remove()
                else:
                    art.set_gid(gid); label, fp = dict(text=code), got[0]
            if label is None:
                self._omit('subdivisions', code); continue
            self.footprints.append(fp)
            self.report['states'].append(dict(code=code, country=row.adm0_a3, placement='leader'))

    def _state_column(self, items):
        """Small north-eastern US states: codes stacked in a tidy column offshore, straight leaders."""
        if not items:
            return
        ax = self.ax
        targets = sorted(((g.representative_point().y, g.representative_point().x, code, gid)
                          for g, code, gid in items), key=lambda t: -t[0])
        step = 6.2 * self.pt * (self.inch / self.fig.dpi)      # one line of 4.5 pt text
        ys = []
        for t in targets:
            ys.append(t[0] if not ys else min(t[0], ys[-1] - step))
        shift = (np.mean([t[0] for t in targets]) - np.mean(ys)) * .5   # keep leaders short
        ys = [y + shift for y in ys]
        base_x = self.project(-67.2, 40.5)[0]
        for attempt in range(12):
            x = base_x + attempt * .05 * self.inch
            arts, fps, boxes, ok = [], [], [], True
            for (ty, tx, code, gid), y in zip(targets, ys):
                a = self._text(code, STATE_SIZE, REGULAR, STATE_TEXT)
                a.set_ha('left'); a.set_position((x, y))
                fp, bb = label_footprint(a, self.renderer, ax)
                arts.append(a); fps.append(fp); boxes.append(bb)
                if not self._free(bb) or self.land.intersects(fp):
                    ok = False
            if ok:
                break
            for a in arts:
                a.remove()
        else:
            for t in targets:
                self._omit('subdivisions', t[2])
            return
        for a, fp, bb, (ty, tx, code, gid), y in zip(arts, fps, boxes, targets, ys):
            a.set_gid(gid); self._claim(bb, fp)
            ax.plot([x - .012 * self.inch, tx], [y, ty], color=LEADER, lw=.22, zorder=11)
            self.report['states'].append(dict(code=code, country='USA', placement='offshore column'))

    def occupied_extents(self):
        return [b.extents.tolist() for b in self.placer.boxes]
