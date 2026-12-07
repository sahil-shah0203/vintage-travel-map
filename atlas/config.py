"""Design constants and page geometry.

Physical dimensions are always inches; type sizes are points. Page-dependent values
(map size, southern latitude, ...) are filled in by `setup()` before anything is drawn,
so every module reads them as `config.NAME` at call time.
"""
from pathlib import Path
from pyproj import Transformer

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / 'data'
FONTS = ROOT / 'fonts'
CACHE = ROOT / '.cache'

# ---- projection ------------------------------------------------------------------------
# Gall stereographic keeps far less polar inflation than Mercator (Greenland ~40% of
# Africa instead of ~106%). The world is cut in the Bering Strait so the Americas,
# Europe and Asia all stay whole.
CUT_LON = -169.3                 # meridian at the left/right page edges
LON_0 = CUT_LON + 180            # map centre (10.7 E)
LON_W, LON_E = CUT_LON, CUT_LON + 360
PROJ = f'+proj=gall +lon_0={LON_0} +datum=WGS84 +units=m +no_defs'
LAT_MAX = 83.85                  # just above the northernmost land (Greenland, 83.6 N)

# ---- frame -----------------------------------------------------------------------------
FRAME_OUTER = 0.28               # page edge -> heavy outer rule
FRAME_INNER = 0.42               # page edge -> fine inner rule (degree band between them)
HEADER_BAND = 1.6875             # title block above the map

# ---- colour ----------------------------------------------------------------------------
PAPER = '#f1e7d4'
INK = '#6b5a45'
LAKE = '#ddd9c6'
TEXT = '#4f4334'
OCEAN = '#5e7280'
PALETTES = {
    # "Classic Parchment": warm sand, dusty sage, pale terracotta, soft clay, blue sage, pale gold
    'classic': ['#d6c095', '#b5b597', '#d2ad93', '#c6b49f', '#acb19c', '#e2cfa8'],
    # "Sage Atlas": a touch greener and more saturated
    'sage': ['#dcc9a2', '#b3ba97', '#d5ad9c', '#c5b6a1', '#a7b9ae', '#e2d2ab'],
    # "Sea Glass": cooler, with blue-green and blush
    'seaglass': ['#e3d5b2', '#bac4a3', '#a9c3bd', '#d8b9ab', '#cbcdb1', '#d0c2a8'],
}
PALETTE = PALETTES['classic']
FILL_FADE = 0.36                 # fraction of each fill mixed toward the paper colour
EDGE_TINT_ALPHA = 0.05           # per band; 10 nested bands 0.008-0.07 in wide
OCEAN_WASH = '#b4b6a2'
OCEAN_BASE_ALPHA = 0.12
OCEAN_COAST_ALPHA = 0.06
ANTARCTICA = '#ece5d3'
# Big countries get fixed palette slots; everything else is graph-coloured.
ANCHORS = {'RUS': 0, 'CAN': 2, 'USA': 1, 'CHN': 4, 'BRA': 0,
           'AUS': 2, 'GRL': 4, 'IND': 5, 'ARG': 3, 'MEX': 0}
RELIEF_STRENGTH = 1.10
RELIEF_ALPHA = 0.90
GRAIN_STRENGTH = 0.60

# ---- page-dependent values (see setup) -------------------------------------------------
WIDTH = HEIGHT = MAP_WIDTH = FINAL_MAP_HEIGHT = FINAL_MAP_BOTTOM = LAT_MIN = None
GEO_CLIP = None


def setup(width=21.1875, height=15.1875, palette=None):
    """Fit the world map to a page: full width, from LAT_MAX down to the bottom rule."""
    global WIDTH, HEIGHT, MAP_WIDTH, FINAL_MAP_HEIGHT, FINAL_MAP_BOTTOM, LAT_MIN, GEO_CLIP, PALETTE
    WIDTH, HEIGHT = float(width), float(height)
    MAP_WIDTH = WIDTH - 2 * FRAME_INNER
    t = Transformer.from_crs(4326, PROJ, always_xy=True)
    xl, _ = t.transform(LON_W + 1e-9, 0)
    xr, _ = t.transform(LON_E - 1e-9, 0)
    _, yt = t.transform(LON_0, LAT_MAX)
    target = HEIGHT - HEADER_BAND - FRAME_INNER       # map height that reaches the inner rule
    lo, hi = -89.0, -40.0
    for _ in range(60):                                # bisection for the southern latitude
        mid = (lo + hi) / 2
        _, yb = t.transform(LON_0, mid)
        if MAP_WIDTH * (yt - yb) / (xr - xl) > target:
            lo = mid
        else:
            hi = mid
    LAT_MIN = round((lo + hi) / 2, 4)
    GEO_CLIP = (LAT_MIN - 1.0, 85.0)                   # geometry runs past the edge: no clip line
    _, yb = t.transform(LON_0, LAT_MIN)
    FINAL_MAP_HEIGHT = MAP_WIDTH * (yt - yb) / (xr - xl)
    FINAL_MAP_BOTTOM = HEIGHT - HEADER_BAND - FINAL_MAP_HEIGHT
    if palette is not None:
        PALETTE = PALETTES[palette] if isinstance(palette, str) else list(palette)
        if len(PALETTE) < 5:
            raise ValueError('A palette needs at least 5 colours for the map colouring to work')
