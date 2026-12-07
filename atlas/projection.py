"""Gall stereographic projection, cut in the Bering Strait."""
import numpy as np
import geopandas as gpd
from pyproj import Transformer
from shapely.geometry import box, MultiPolygon
from shapely.affinity import translate
from . import config as C

FORWARD = Transformer.from_crs(4326, C.PROJ, always_xy=True)
INVERSE = Transformer.from_crs(C.PROJ, 4326, always_xy=True)


def wrap_lon(lon):
    lon = np.asarray(lon, dtype=float)
    return np.where(lon < C.CUT_LON, lon + 360, lon)


def project(lon, lat):
    """Longitude/latitude -> projected map units (metres)."""
    x, y = FORWARD.transform(wrap_lon(lon), lat)
    return x, np.asarray(y)


def map_bounds():
    left, bottom = project(C.LON_W + 1e-9, C.LAT_MIN)
    right, top = project(C.LON_E - 1e-9, C.LAT_MAX)
    return float(left), float(bottom), float(right), float(top)


def split_geographic(geom):
    """Clip to the mapped latitudes and move everything west of the cut to the east side."""
    if geom is None or geom.is_empty:
        return geom
    south, north = C.GEO_CLIP
    east = geom.intersection(box(C.CUT_LON + 1e-6, south, 180, north))
    west = geom.intersection(box(-180, south, C.CUT_LON - 1e-6, north))
    if west.is_empty:
        return east
    west = translate(west, xoff=360)
    return east.union(west) if not east.is_empty else west


def _polygonal_only(geom):
    # make_valid can return a collection with a stray seam line; a line spanning the
    # Bering cut would otherwise be filled as a stripe across the map.
    if geom.geom_type != 'GeometryCollection':
        return geom
    parts = [p for g in geom.geoms for p in (g.geoms if g.geom_type == 'MultiPolygon' else [g])
             if p.geom_type == 'Polygon']
    return MultiPolygon(parts) if parts else geom


def to_display(frame):
    """Geographic (EPSG:4326) frame -> clipped, wrapped, projected frame."""
    frame = frame.to_crs(4326).copy()
    frame['geometry'] = frame.geometry.apply(split_geographic)
    frame = frame[~frame.geometry.is_empty & frame.geometry.notna()]
    out = gpd.GeoDataFrame(frame, geometry='geometry', crs=4326).to_crs(C.PROJ)
    out['geometry'] = out.geometry.make_valid().apply(_polygonal_only)
    return out
