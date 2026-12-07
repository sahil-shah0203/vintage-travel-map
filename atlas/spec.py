"""Load and check a map's YAML settings file. See examples/*/map.yaml for the format."""
from dataclasses import dataclass, field
from pathlib import Path
import yaml


@dataclass
class Place:
    name: str
    lon: float
    lat: float
    label: bool = True          # False: a faint pin dot only


@dataclass
class MapSpec:
    path: Path
    title: str = "The Places We'll Go"
    quote: str = ''
    names: str = ''
    established: str = ''
    page: tuple = (21.1875, 15.1875)
    palette: object = 'classic'
    places: list = field(default_factory=list)
    heart: Place = None
    hide_names_in: list = field(default_factory=list)
    travel_cities: bool = True
    extra_cities: list = field(default_factory=list)
    exclude_cities: list = field(default_factory=list)
    city_style: str = 'dots'
    subdivision_labels: list = field(default_factory=lambda: ['USA', 'CAN', 'AUS'])
    subdivision_lines: list = field(default_factory=lambda: ['USA', 'CAN', 'AUS'])
    us_offshore_column: list = field(default_factory=lambda: ['MA', 'NJ', 'MD'])
    us_skip_small: list = field(default_factory=lambda: ['VT', 'NH', 'RI', 'CT', 'DE', 'WV'])
    legend_title: str = 'PLACES'
    legend_rows: list = field(default_factory=lambda: ['BEEN THERE', 'BEEN TOGETHER', 'YET TO EXPLORE'])
    legend_blank_rows: int = 3
    legend_position: str = 'bottom-left'
    credit: str = 'Gall Stereographic Projection'

    @property
    def slug(self):
        return self.path.parent.name if self.path.name == 'map.yaml' else self.path.stem


def _place(item, where):
    try:
        return Place(name=str(item['name']), lon=float(item['lon']), lat=float(item['lat']),
                     label=bool(item.get('label', True)))
    except (KeyError, TypeError, ValueError):
        raise ValueError(f'{where}: each place needs name, lon and lat (got {item!r})') from None


def load(path):
    path = Path(path)
    raw = yaml.safe_load(path.read_text(encoding='utf-8')) or {}
    spec = MapSpec(path=path)
    known = set(MapSpec.__dataclass_fields__) - {'path'}
    nested = {'legend', 'subdivisions', 'cities'}
    unknown = set(raw) - known - nested
    if unknown:
        raise ValueError(f'{path}: unknown setting(s): {", ".join(sorted(unknown))}')
    for key in ('title', 'quote', 'names', 'established', 'credit', 'palette', 'city_style'):
        if key in raw:
            setattr(spec, key, raw[key])
    spec.established = str(spec.established or '')
    if 'page' in raw:
        spec.page = (float(raw['page']['width']), float(raw['page']['height']))
    spec.places = [_place(p, 'places') for p in raw.get('places') or []]
    if raw.get('heart'):
        spec.heart = _place(raw['heart'], 'heart')
    spec.hide_names_in = [c.upper() for c in raw.get('hide_names_in') or []]
    cities = raw.get('cities') or {}
    spec.travel_cities = bool(cities.get('popular', True))
    spec.extra_cities = [_place(p, 'cities.extra') for p in cities.get('extra') or []]
    spec.exclude_cities = list(cities.get('exclude') or [])
    sub = raw.get('subdivisions') or {}
    for key, attr in [('labels', 'subdivision_labels'), ('lines', 'subdivision_lines'),
                      ('us_offshore_column', 'us_offshore_column'), ('us_skip_small', 'us_skip_small')]:
        if key in sub:
            setattr(spec, attr, [str(c).upper() for c in sub[key] or []])
    legend = raw.get('legend') or {}
    spec.legend_title = legend.get('title', spec.legend_title)
    spec.legend_rows = list(legend.get('rows', spec.legend_rows))
    spec.legend_blank_rows = int(legend.get('blank_rows', spec.legend_blank_rows))
    spec.legend_position = legend.get('position', spec.legend_position)
    if len(spec.legend_rows) > 3 or spec.legend_blank_rows > 3:
        raise ValueError('legend: at most 3 rows and 3 blank rows')
    if spec.legend_position not in ('bottom-left', 'bottom-center'):
        raise ValueError('legend.position must be bottom-left or bottom-center')
    if spec.city_style not in ('dots', 'halo', 'plain'):
        raise ValueError('city_style must be dots, halo or plain')
    return spec
