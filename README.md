# Vintage Travel Map

**Turn a list of your places into a print-ready, antique-style world map poster.**

Write a short settings file with your names, the places that matter to you and a little heart where it all started. One command gives you a 300 DPI poster (PNG, PDF and editable SVG) with real shaded terrain, hand-tuned atlas typography and room around every city for a map pin.

![A finished poster](docs/images/hero.jpg)
<sub>`examples/payal-and-kabir`: 21.1875 × 15.1875 in. Everything on it is generated; nothing was placed by hand.</sub>

It started as an anniversary gift (pinned to a cork board, with photos taped around the frame) and grew into a small cartography engine. The examples use made-up names.

---

## Up close

| | |
|---|---|
| ![Europe](docs/images/detail-europe.jpg) | ![Caribbean](docs/images/detail-caribbean.jpg) |
| **One type size per class.** Every country name is 4.8 pt; if it can't fit inside its own borders at that size, it gets a standard abbreviation (DEN., NETH.) *at the same size*, or no name at all. Nothing is ever shrunk to squeeze in. | **Islands are named beside themselves**, never over a neighbour, and the UK and the Bahamas get a hand-picked patch of open water. |
| ![Terrain](docs/images/detail-terrain.jpg) | ![India](docs/images/detail-india.jpg) |
| **Real terrain.** Natural Earth's shaded relief is resampled straight into the map projection and printed as a faint lithographic wash, plus paper grain on the land only. | **Optional internal borders** for any country Natural Earth has states/provinces for (US, Canada, Australia, India, Brazil, China, Russia, Indonesia, South Africa). |
| ![US Northeast](docs/images/detail-us-northeast.jpg) | ![Legend](docs/images/detail-legend.jpg) |
| **State codes**, with the tiny north-eastern states stacked in an offshore column the way printed atlases do it. Here the US uses `hide_names_in`: your places show as faint pin dots, and the heart marks home. | **A pin legend** with 4.5 mm circles and write-in rows. It finds its own clear patch of ocean. |

![Title block](docs/images/detail-title.jpg)

## Same engine, different story

![Honeymoon example](docs/images/example-honeymoon.jpg)
<sub>`examples/honeymoon`: a standard 24 × 18 in print, the greener **sage** palette, haloed city names and a centred legend. Only the settings file is different.</sub>

Some other things it's good for:
- a "places we've lived" map for a family, with one write-in row per kid;
- a wedding or anniversary gift with the venue as the heart;
- a study-abroad map, or a bucket list for a new couple;
- a travel scratch-map alternative you push pins into;
- a classroom wall map (`cities: {popular: false}`, no heart, legend rows of your own).

---

## Under the hood

No Illustrator, no Figma, no tracing. The poster is about 1,900 lines of Python: GIS libraries to read and project real geographic data, a graph-colouring algorithm, raster processing for the terrain, and a collision-aware typesetter. Everything comes out of matplotlib as vectors.

### The pipeline

```mermaid
flowchart LR
    yaml["map.yaml<br/><i>your names + places</i>"] --> spec["spec.py<br/>validate settings"]
    spec --> geom["config.py<br/>page geometry,<br/>solve map bounds"]
    ne[("Natural Earth<br/>shapefiles<br/>+ relief raster")] --> geo
    geom --> geo["geography.py<br/>load + project<br/>~250 countries"]
    geo --> col["palette.py<br/>adjacency graph<br/>→ DSATUR colouring"]
    geo --> ter["terrain.py<br/>reproject relief,<br/>paper + grain<br/><i>(cached)</i>"]
    col --> fig["render.py<br/>matplotlib figure<br/>fills + edge tint"]
    ter --> fig
    fig --> lab["labels.py<br/>collision-aware<br/>type placement"]
    lab --> lines["finishing.py<br/>linework minus<br/>text footprints"]
    lines --> orn["ornaments.py<br/>frame, compass,<br/>legend, heart"]
    orn --> out[/"PNG · PDF · SVG<br/>+ report.json"/]
```

### Watch a poster build itself

`--stages LON LAT` snapshots one patch of the map after every stage of the pipeline. Here is Europe and the Mediterranean, from a blank sheet to the finished print:

![Pipeline stages](docs/images/pipeline-stages.jpg)

### Tech stack

| Library | Job here |
|---|---|
| **GeoPandas** + **Shapely 2** | Country polygons, buffers, unions and intersections. Every label footprint is a Shapely polygon tested against borders and coastlines. `STRtree` spatial indexes find neighbouring countries; `polylabel` finds the most "inland" point to centre a name on. |
| **pyproj** | Gall stereographic forward and inverse transforms, plus the Bering Strait cut. |
| **rasterio** | Reads the 233-megapixel shaded-relief GeoTIFF, resamples it into the projected grid and rasterises land masks for the grain and paper layers. |
| **NumPy** + **SciPy** | The terrain and paper maths: a Gaussian band-pass splits fine relief from broad highlands, a Euclidean distance transform keeps coastal lowlands deeper, and five octaves of seeded noise make the paper. |
| **matplotlib** | The renderer. One 300 DPI figure, with every element a real artist. Saves the same figure as raster PNG, vector PDF and SVG with layer ids. |
| **fontTools** | Cuts static Regular, Medium and Italic instances out of EB Garamond's variable font at setup. |
| **Pillow** | Previews and the README figures. |
| **PyYAML** + dataclasses | The settings file, with checks that catch typos ("unknown setting `plaette`"). |

### By the numbers

| | |
|---|---|
| Countries coloured | 242, on a graph of 329 borders, using 6 colours with no neighbours alike |
| Labels placed automatically | about 300 (126 countries, 75 cities, 64 states, 30 seas, 8 oceans) |
| Labels left out, each with a logged reason | about 100 (see `report.json`) |
| Candidate positions tested per city | 16, each scored against every border and placed label |
| Relief raster read | 21,600 × 10,800 px |
| Output | 6,356 × 4,556 px PNG, plus a ~45 MB vector PDF |
| Render time | ~4 min draft, ~5 min full, on a laptop |

---

## Quick start

Needs Python 3.11+ and about 400 MB of disk for the map data.

```bash
git clone https://github.com/sahil-shah0203/vintage-travel-map
cd vintage-travel-map
python -m venv .venv
.venv/bin/pip install -r requirements.txt        # Windows: .venv\Scripts\pip ...
.venv/bin/python -m atlas setup                  # downloads Natural Earth data and fonts (once)

.venv/bin/python -m atlas render examples/payal-and-kabir/map.yaml --draft   # ~4 min preview
.venv/bin/python -m atlas render examples/payal-and-kabir/map.yaml           # ~5 min, print files
```

Output lands in `out/<map name>/`:

| File | Use |
|---|---|
| `map.pdf` | Send this to the printer. Print at **actual size / 100%**, matte paper. |
| `map.svg` | Editable vectors for Illustrator or Inkscape; labels, layers and ornaments carry ids. |
| `map.png` | 300 DPI raster. |
| `preview.jpg` | 1800 px, for texting to friends. |
| `report.json` | Every label placed and every one left out, with the reason. |

The first render at a new page size spends a few extra minutes building the terrain and paper layers; after that they're cached.

## Make your own

Copy an example to `my_maps/` (git-ignored, so your real names and places never get committed) and edit it:

```yaml
title: The Places We'll Go
quote: Not all who wander are lost.
names: Payal & Kabir
established: 2024
page: {width: 24, height: 18}           # inches; the map always fills the width
palette: classic                        # classic | sage | seaglass | [6 hex colours]

heart: {name: Chicago, lon: -87.630, lat: 41.878}
places:                                 # always shown
  - {name: Lisbon, lon: -9.139, lat: 38.722}
  - {name: Kyoto,  lon: 135.768, lat: 35.012}
  - {name: Home,   lon: -97.743, lat: 30.267, label: false}   # just a pin dot

hide_names_in: [USA]     # small on a world map: places there become pin dots only
city_style: dots         # dots | halo | plain (what to do when a name would cross a line)

cities:
  popular: true          # ~110 well-known destinations, added wherever there is room
  exclude: [Las Vegas]
  extra: [{name: Udaipur, lon: 73.712, lat: 24.585}]

subdivisions:
  labels: [USA, CAN, AUS]          # state / province codes
  lines:  [USA, CAN, AUS, IND]     # faint internal borders

legend:
  title: Places
  rows: [Been There, Been Together, Yet to Explore]
  blank_rows: 3
  position: bottom-left            # or bottom-center
credit: Gall Stereographic Projection
```

`examples/payal-and-kabir/map.yaml` documents every option. Type, spacing and colours live at the top of `atlas/labels.py` and `atlas/config.py`.

---

## How it works

```
map.yaml ─► page geometry ─► countries, lakes ─► colouring ─► fills + edge tint ─► terrain + grain
        ─► type placement (oceans → your places → seas → countries → cities → states)
        ─► linework broken around type ─► ornaments ─► PNG / PDF / SVG
```

**Projection.** The world is drawn in the **Gall stereographic** projection, x = Rλ/√2 and y = R(1 + √2/2)·tan(φ/2). It's a compromise that keeps Greenland at about 40% of Africa's size (Mercator shows it as big as Africa) without the squashed look of equal-area maps. The map is cut in the Bering Strait so no continent is split. The page fixes the width, and the southern edge of the map is solved by bisection so it lands exactly on the frame. That's why Antarctica just peeks in along the bottom at any print size.

![Projection comparison](docs/images/projections.jpg)

**Colouring.** No two neighbouring countries share a colour. Countries are coloured with **DSATUR** graph colouring: always colour next the country whose neighbours already use the most different colours. The neighbour graph has 329 edges and counts countries within 2 km as touching, so slivers don't get missed. Among the colours still allowed, the code picks the one with the most contrast to its neighbours, and big countries are balanced across the palette so no single colour dominates. The fills are then faded toward the paper, and a soft band of each country's full colour runs along its borders.

![Country adjacency graph](docs/images/adjacency-graph.jpg)
<sub>The graph being coloured: one node per country, sized by how many neighbours it has. China (17 neighbours, counting Hong Kong and Macau) and Russia (14) are the most connected. Island nations are nodes with no edges.</sub>

**Type placement** is the heart of it. Every label is measured as a *footprint* (its rendered, padded and rotated text box in map coordinates) and checked against a pixel collision list of everything already placed. Things are placed in priority order, so what matters most gets first pick:

1. Ornaments and **pin zones** are reserved first. A 1/8″ map pin head is 9 pt across, so travel cities are kept at least 0.18″ apart (popular ones win ties), and each dot keeps a free square around it.
2. **Your places**, then oceans and seas in open water.
3. **Countries:** the 15 largest get letter-spaced capitals. Each name searches a grid of points inside its own country, nearest the *pole of inaccessibility* first, trying horizontal, then two lines, then gentle rotations. Next comes the abbreviation at the same size, then a spot beside the coast for islands. If none fits, the name is left off.
4. **Cities:** each name tries 16 positions around its dot (8 directions × 2 distances), and each candidate gets a score:

   *6 × (share on a foreign country) + 1 (straddles a coast) + 4 (nearer another city's dot than its own) + 1.2 (letters cross a border or coast) + small nudges preferring right-of-dot*

   The lowest score wins. With `city_style: dots`, if even the best spot crosses a line, the name is dropped and the place keeps a faint pin dot.

![Label placement, traced](docs/images/label-placement.png)
<sub>Generated with `--trace Barcelona Paris Rome`. Every box is a position the algorithm considered.</sub>

5. **State codes** go inside their states, small north-eastern ones in an offshore column, and the rest get a short hairline leader.
6. Finally, the **linework**: borders, coastal water lines, dashed tropics, rhumb lines from three wind roses and state lines. Lines are broken wherever text sits, so nothing runs through a word.

**Terrain** comes from Natural Earth's 21,600 × 10,800 *Gray Earth* shaded relief. It's resampled row by row into the projected grid, split into fine local relief and a broad highland wash, then printed as semi-transparent light and dark ink. The aged paper is multi-scale noise darkening toward the edges, and the ink grain is masked to land.

## How it got here

![Evolution](docs/images/evolution.jpg)

The poster went through eight revisions. Revision 6 brought the move from Patterson/Mercator to Gall; revision 7 added the atlas frame and coastal water lines; revision 8 was a full redesign, with the uniform type scale, pin-aware cities, terrain and Antarctica. The colour scheme was chosen from rendered samples:

![Palette samples](docs/images/palettes.jpg)

## Project layout

```
atlas/
  config.py       page geometry, projection, colours
  spec.py         map.yaml loader and checks
  projection.py   Gall stereographic, Bering Strait cut
  geography.py    countries, lakes, subdivisions, linework
  palette.py      DSATUR colouring
  terrain.py      shaded relief, paper and grain layers (cached)
  placement.py    fonts, label footprints, collision bookkeeping, callouts
  labels.py       the labeller: oceans, seas, countries, cities, states
  finishing.py    parallels and coastal water lines
  ornaments.py    frame, title, compass, wind roses, legend, heart
  catalog.py      names, abbreviations, seas, popular travel cities
  render.py       the pipeline
examples/         public example maps
docs/             README images (python docs/make_figures.py rebuilds them)
my_maps/          your private maps (git-ignored)
```

## Credits

- Map data and shaded relief: [Natural Earth](https://www.naturalearthdata.com/), public domain.
- Typeface: [EB Garamond](https://github.com/georgd/EB-Garamond) by Georg Duffner and Octavio Pardo, SIL Open Font License.
- Built with matplotlib, GeoPandas, Shapely, pyproj and rasterio.

Code is MIT-licensed. Country names and borders follow Natural Earth's de facto conventions; check them before giving a map as a gift.
