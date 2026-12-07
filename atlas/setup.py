"""Download public-domain Natural Earth data and the SIL OFL EB Garamond typeface."""
import hashlib
import json
import urllib.request
import zipfile
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from . import config as C

NATURAL_EARTH = {
    'ne_50m_admin_0_countries': '50m_cultural/ne_50m_admin_0_countries.zip',
    'ne_50m_admin_1_states_provinces': '50m_cultural/ne_50m_admin_1_states_provinces.zip',
    'ne_50m_admin_1_states_provinces_lines': '50m_cultural/ne_50m_admin_1_states_provinces_lines.zip',
    'ne_50m_lakes': '50m_physical/ne_50m_lakes.zip',
    'GRAY_HR_SR': '10m_raster/GRAY_HR_SR.zip',          # shaded relief, ~300 MB
}
FONT_BASE = 'https://raw.githubusercontent.com/google/fonts/main/ofl/ebgaramond/'


def _download(url, target):
    print('  downloading', url, flush=True)
    part = target.with_suffix('.part')
    urllib.request.urlretrieve(url, part)
    part.replace(target)


def data():
    C.DATA.mkdir(exist_ok=True)
    manifest = []
    for name, key in NATURAL_EARTH.items():
        folder = C.DATA / name
        url = 'https://naturalearth.s3.amazonaws.com/' + key
        if folder.exists() and any(folder.iterdir()):
            print('  have', name)
            continue
        target = C.DATA / (name + '.zip')
        if not target.exists():
            _download(url, target)
        folder.mkdir(exist_ok=True)
        with zipfile.ZipFile(target) as archive:
            for member in archive.infolist():
                if not (folder / member.filename).resolve().is_relative_to(folder.resolve()):
                    raise ValueError('Unsafe path in archive: ' + member.filename)
            archive.extractall(folder)
        manifest.append(dict(name=name, url=url, sha256=hashlib.sha256(target.read_bytes()).hexdigest(),
                             license='Public domain (naturalearthdata.com/about/terms-of-use)'))
        target.unlink()
    if manifest:
        (C.DATA / 'manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')


def fonts():
    C.FONTS.mkdir(exist_ok=True)
    for remote, local in [('EBGaramond%5Bwght%5D.ttf', 'EBGaramond-Variable.ttf'),
                          ('EBGaramond-Italic%5Bwght%5D.ttf', 'EBGaramond-Italic-Variable.ttf'),
                          ('OFL.txt', 'OFL.txt')]:
        if not (C.FONTS / local).exists():
            _download(FONT_BASE + remote, C.FONTS / local)
    # Static instances embed reliably in PDF and SVG.
    for source, target, weight in [('EBGaramond-Variable.ttf', 'EBGaramond-Regular.ttf', 400),
                                   ('EBGaramond-Variable.ttf', 'EBGaramond-Medium.ttf', 500),
                                   ('EBGaramond-Italic-Variable.ttf', 'EBGaramond-Italic.ttf', 400)]:
        if not (C.FONTS / target).exists():
            instantiateVariableFont(TTFont(C.FONTS / source), {'wght': weight}, inplace=True).save(C.FONTS / target)


def main():
    print('Natural Earth data')
    data()
    print('EB Garamond')
    fonts()
    print('Ready. Try:  python -m atlas render examples/payal-and-kabir/map.yaml --draft')
