"""Natural Earth countries, lakes and subdivisions as projected, drawable vector paths."""
import geopandas as gpd
import numpy as np
from matplotlib.path import Path as MplPath
from matplotlib.patches import PathPatch
from matplotlib.colors import to_rgb
from shapely.geometry.polygon import orient
from shapely import union_all
from . import config as C
from .projection import to_display


def load():
    countries = gpd.read_file(C.DATA / 'ne_50m_admin_0_countries' / 'ne_50m_admin_0_countries.shp')
    countries = to_display(countries.sort_values('ADM0_A3')).reset_index(drop=True)
    lakes = to_display(gpd.read_file(C.DATA / 'ne_50m_lakes' / 'ne_50m_lakes.shp')).reset_index(drop=True)
    return countries, lakes


def subdivisions(codes):
    """States/provinces of the given countries (ISO A3), projected."""
    src = gpd.read_file(C.DATA / 'ne_50m_admin_1_states_provinces' / 'ne_50m_admin_1_states_provinces.shp')
    return to_display(src[src.adm0_a3.isin(list(codes))]).reset_index(drop=True)


def subdivision_lines(countries, codes, inset):
    """Internal state/province borders only (no coastlines), clipped inside each country.

    Matched by country *name*: in Natural Earth's lines file India's rows carry
    Indonesia's ADM0_A3 code."""
    if not codes:
        return gpd.GeoSeries([], crs=C.PROJ)
    src = gpd.read_file(C.DATA / 'ne_50m_admin_1_states_provinces_lines' / 'ne_50m_admin_1_states_provinces_lines.shp')
    out = []
    for code in codes:
        rows = countries[countries.ADM0_A3 == code]
        if rows.empty:
            continue
        lines = src[src.ADM0_NAME == rows.ADMIN.iloc[0]]
        if lines.empty:
            print(f'  note: no state/province lines available for {code}')
            continue
        geom = union_all(list(to_display(lines).geometry))
        out.append(geom.intersection(rows.geometry.iloc[0].buffer(-inset)))
    return gpd.GeoSeries(out, crs=C.PROJ)


def polygons(geom):
    if geom.geom_type == 'Polygon':
        yield geom
    elif hasattr(geom, 'geoms'):
        for part in geom.geoms:
            yield from polygons(part)


def compound_path(geom):
    paths = []
    for polygon in polygons(geom):
        polygon = orient(polygon, sign=1)
        for ring in [polygon.exterior, *polygon.interiors]:
            points = np.asarray(ring.coords)
            codes = np.full(len(points), MplPath.LINETO, dtype=np.uint8)
            codes[0], codes[-1] = MplPath.MOVETO, MplPath.CLOSEPOLY
            paths.append(MplPath(points, codes))
    return MplPath.make_compound_path(*paths)


def linework(ax, countries, lakes):
    # Union the boundaries once so shared borders do not get double ink.
    borders = union_all(list(countries[countries.ADM0_A3 != 'ATA'].geometry.boundary))
    gpd.GeoSeries([borders], crs=C.PROJ).plot(ax=ax, color=C.INK, linewidth=.26, alpha=.55, zorder=5)
    coast = union_all(list(countries.geometry)).boundary
    gpd.GeoSeries([coast], crs=C.PROJ).plot(ax=ax, color=C.INK, linewidth=.34, alpha=.70, zorder=6)
    for row in lakes.itertuples():
        p = PathPatch(compound_path(row.geometry), facecolor=C.LAKE, edgecolor='none',
                      linewidth=0, alpha=.95, zorder=7)
        p.set_gid('lake-' + str(row.Index))
        ax.add_patch(p)
