"""Raster layers: real shaded relief, aged paper and printed ink grain.

The relief comes from Natural Earth's Gray Earth (GRAY_HR_SR), resampled straight into
the map's projected grid. Layers are cached per page size in .cache/ because the first
build takes a few minutes.
"""
import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.transform import from_bounds
from rasterio.features import rasterize
from scipy.ndimage import gaussian_filter, distance_transform_edt
from PIL import Image
from matplotlib.colors import to_rgb
from . import config as C
from .projection import INVERSE, map_bounds

DPI = 300


def _relief_source():
    return next((C.DATA / 'GRAY_HR_SR').rglob('*.tif'))


def _sample_relief(path, bounds, mw, mh):
    """Resample the global relief raster into the projected map grid, one row-latitude at a time."""
    left, bottom, right, top = bounds
    with rasterio.open(_relief_source()) as src:
        gray_source = src.read(1, out_shape=(src.height, mw), resampling=Resampling.cubic)
    # Source columns run -180..180; the page starts at the Bering Strait cut.
    gray_source = np.roll(gray_source, -round((C.LON_W + 180) / 360 * mw), axis=1)
    output_y = top - (np.arange(mh) + .5) / mh * (top - bottom)
    _, lats = INVERSE.transform(np.zeros(mh), output_y)
    rows = (90 - np.asarray(lats)) / 180 * gray_source.shape[0] - .5
    rows = np.clip(rows, 0, gray_source.shape[0] - 1.000001)
    lower = np.floor(rows).astype(int)
    weight = rows - lower
    gray = np.empty((mh, mw), dtype='float32')
    for start in range(0, mh, 100):
        end = min(start + 100, mh)
        gray[start:end] = (gray_source[lower[start:end]] * (1 - weight[start:end, None])
                           + gray_source[lower[start:end] + 1] * weight[start:end, None])
    with rasterio.open(path, 'w', driver='GTiff', width=mw, height=mh, count=1, dtype='float32',
                       crs=C.PROJ, transform=from_bounds(*bounds, mw, mh), compress='deflate') as dst:
        dst.write(gray, 1)
    return gray


def relief_rgba(gray, countries, bounds):
    height, width = gray.shape
    transform = from_bounds(*bounds, width, height)
    land = rasterize([(g, 1) for g in countries.geometry], out_shape=(height, width),
                     transform=transform, dtype='uint8')
    antarctica = rasterize([(g, 1) for g in countries[countries.ADM0_A3 == 'ATA'].geometry],
                           out_shape=(height, width), transform=transform, dtype='uint8')
    # Local relief plus a light wash over high ground; coastal lowlands stay deeper.
    smooth = gaussian_filter(gray, sigma=max(.45, width / 11000))
    broad = gaussian_filter(smooth, sigma=width / 300)
    tone = (smooth - broad) * 1.25 + np.maximum(broad - 160, 0) * .55
    coast_distance = distance_transform_edt(land)
    tone -= 11 * np.exp(-coast_distance / (width / 360)) * land
    tone *= C.RELIEF_STRENGTH
    tone *= np.where(antarctica, .30, 1.)
    opacity = np.where(tone < 0, -tone / 125, tone / 160)
    opacity = np.clip(opacity, 0, .40) * land
    rgba = np.zeros((height, width, 4), dtype=np.uint8)
    rgba[:, :, :3] = np.where((tone < 0)[:, :, None], [89, 78, 59], [255, 250, 231])
    rgba[:, :, 3] = np.round(opacity * 255).astype('uint8')
    return rgba, land


def paper_field(width, height):
    rng = np.random.default_rng(2025)
    # Multiscale paper formation and fine fibres, without fake tears or stains.
    grain = rng.normal(0, .90, (height, width)).astype('float32')
    for scale, amplitude in [(4, 1.35), (15, 1.45), (48, 2.0), (150, 2.4), (450, 1.6)]:
        small = rng.normal(0, 1, (max(3, height // scale), max(3, width // scale))).astype('float32')
        grain += np.asarray(Image.fromarray(small).resize((width, height), Image.Resampling.BICUBIC)) * amplitude
    return grain


def paper(width, height):
    grain = paper_field(width, height)
    yy, xx = np.ogrid[-1:1:complex(height), -1:1:complex(width)]
    age = (np.abs(xx) ** 7 + np.abs(yy) ** 7) * 3.0        # slightly darker toward the edges
    rgb = np.array(to_rgb(C.PAPER)) * 255
    return np.clip(rgb + grain[:, :, None] * [.85, 1, 1.13] - age[:, :, None] * [.6, 1, 1.35], 0, 255).astype('uint8')


def grain_overlay(width, height):
    grain = paper_field(width, height)
    out = np.empty((height, width, 4), dtype='uint8')
    out[:, :, :3] = np.where((grain < 0)[:, :, None], [108, 88, 56], [255, 249, 230])
    out[:, :, 3] = np.clip(abs(grain) * 1.6, 0, 25).astype('uint8')
    return out


def ensure_layers(countries):
    """Return paths to (paper, terrain, ink grain) for the current page, building them if needed."""
    mw, mh = round(C.MAP_WIDTH * DPI), round(C.FINAL_MAP_HEIGHT * DPI)
    pw, ph = round(C.WIDTH * DPI), round(C.HEIGHT * DPI)
    folder = C.CACHE / f'layers_{pw}x{ph}'
    folder.mkdir(parents=True, exist_ok=True)
    paths = folder / 'paper.png', folder / 'terrain.png', folder / 'ink_grain.png'
    if all(p.exists() for p in paths):
        return paths
    bounds = map_bounds()
    relief = folder / 'relief.tif'
    if relief.exists():
        with rasterio.open(relief) as src:
            gray = src.read(1)
    else:
        print('  sampling shaded relief (first run for this page size, a few minutes)', flush=True)
        gray = _sample_relief(relief, bounds, mw, mh)
    rgba, land = relief_rgba(gray, countries, bounds)
    Image.fromarray(rgba).save(paths[1], dpi=(DPI, DPI))
    print('  making paper texture', flush=True)
    Image.fromarray(paper(pw, ph)).save(paths[0], dpi=(DPI, DPI))
    grain = grain_overlay(mw, mh)
    grain[:, :, 3] = (grain[:, :, 3] * land).astype('uint8')   # grain only on printed land
    Image.fromarray(grain).save(paths[2], dpi=(DPI, DPI))
    return paths
