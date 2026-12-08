"""Command line.

  python -m atlas setup                          download map data and fonts (once)
  python -m atlas render examples/x/map.yaml     full 300 DPI poster: PNG, PDF, SVG
  python -m atlas render map.yaml --draft        quick 150 DPI preview
"""
import argparse
import os
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(prog='python -m atlas', description='Vintage travel map posters.')
    sub = parser.add_subparsers(dest='command', required=True)
    sub.add_parser('setup', help='download Natural Earth data and EB Garamond fonts')
    r = sub.add_parser('render', help='render a poster from a settings file')
    r.add_argument('settings', help='path to a map.yaml')
    r.add_argument('--out', help='output folder (default: out/<map name>)')
    r.add_argument('--draft', action='store_true', help='150 DPI preview only, no PDF/SVG')
    r.add_argument('--trace', nargs='*', default=[], metavar='CITY',
                   help='also save close-ups showing every position tried for these city names')
    r.add_argument('--stages', nargs=2, type=float, metavar=('LON', 'LAT'),
                   help='also save a close-up of this spot after every pipeline stage')
    args = parser.parse_args()
    from . import config as C
    os.environ.setdefault('MPLCONFIGDIR', str(C.CACHE / 'matplotlib'))
    if args.command == 'setup':
        from .setup import main as setup
        setup()
        return
    from .spec import load
    from .render import render
    spec = load(args.settings)
    missing = [p for p in [C.DATA / 'GRAY_HR_SR', C.FONTS / 'EBGaramond-Regular.ttf'] if not p.exists()]
    if missing:
        raise SystemExit('Map data or fonts are missing. Run:  python -m atlas setup')
    out = Path(args.out) if args.out else C.ROOT / 'out' / spec.slug
    render(spec, out, draft=args.draft, trace=args.trace, stages=args.stages)
    print('Done:', out)


if __name__ == '__main__':
    main()
