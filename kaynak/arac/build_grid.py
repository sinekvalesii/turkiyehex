"""Türkiye Hex — veri hazırlama. Çıktı: game/data.js
Kaynaklar: il sınırları (cihadturhan/tr-geojson), ETOPO1 10' (NOAA, fatiando-data),
Natural Earth (göller, nehirler, limanlar, yollar, yerleşimler), GEM Global Active Faults,
WRI Global Power Plant Database, OurAirports, TÜİK (nüfus 2025, kişi başı GSYH 2024), üniversite sayıları.
"""
import json, csv, math, sys
import numpy as np, h5py
from shapely.geometry import shape, Point, box
from shapely.strtree import STRtree
from shapely.ops import unary_union

DL = '/home/claude/dl/'; B = '/home/claude/build/'
S = float(sys.argv[1]) if len(sys.argv) > 1 else 7.7  # hex yarıçapı km

LAT0 = 39.0
KX = 111.32 * math.cos(math.radians(LAT0)); KY = 110.57
def proj(lon, lat): return lon * KX, lat * KY
def unproj(x, y): return x / KX, y / KY

# --- iller
gj = json.load(open('/home/claude/geo/tr.json'))
provs = []
for f in gj['features']:
    n = f['properties']['name']
    if n == 'Afyon': n = 'Afyonkarahisar'
    provs.append((n, shape(f['geometry']).buffer(0)))
pgeoms = [g for _, g in provs]
ptree = STRtree(pgeoms)
TR = unary_union(pgeoms)

def rd(fn, t=float): return {k: t(v) for k, v in (l.split(';') for l in open(B + fn).read().split())}
POP = rd('pop2025.txt', int); GDP = rd('gdp2024usd.txt', int); UNI = rd('uni.txt', int)

REG = {}
for r, ns in {
 'Marmara': 'Balıkesir Bilecik Bursa Çanakkale Edirne İstanbul Kırklareli Kocaeli Sakarya Tekirdağ Yalova',
 'Ege': 'Afyonkarahisar Aydın Denizli İzmir Kütahya Manisa Muğla Uşak',
 'Akdeniz': 'Adana Antalya Burdur Hatay Isparta Kahramanmaraş Mersin Osmaniye',
 'İç Anadolu': 'Aksaray Ankara Çankırı Eskişehir Karaman Kayseri Kırıkkale Kırşehir Konya Nevşehir Niğde Sivas Yozgat',
 'Karadeniz': 'Amasya Artvin Bartın Bayburt Bolu Çorum Düzce Giresun Gümüşhane Karabük Kastamonu Ordu Rize Samsun Sinop Tokat Trabzon Zonguldak',
 'Doğu Anadolu': 'Ağrı Ardahan Bingöl Bitlis Elazığ Erzincan Erzurum Hakkari Iğdır Kars Malatya Muş Tunceli Van',
 'Güneydoğu Anadolu': 'Adıyaman Batman Diyarbakır Gaziantep Kilis Mardin Siirt Şanlıurfa Şırnak'}.items():
    for n in ns.split(): REG[n] = r
assert len(REG) == 81, len(REG)

# --- DEM
f = h5py.File(DL + 'topo.nc', 'r')
LON = f['longitude'][:]; LAT = f['latitude'][:]; Z = f['topography'][:].astype(float)
def elev(lon, lat):
    i = (lon - LON[0]) / (LON[1] - LON[0]); j = (lat - LAT[0]) / (LAT[1] - LAT[0])
    i0, j0 = int(i), int(j); di, dj = i - i0, j - j0
    z = Z[j0:j0+2, i0:i0+2]
    return (z[0,0]*(1-di)*(1-dj) + z[0,1]*di*(1-dj) + z[1,0]*(1-di)*dj + z[1,1]*di*dj)

# --- göller
lk = json.load(open(DL + 'ne_10m_lakes.geojson'))
lakes = [shape(x['geometry']).buffer(0) for x in lk['features'] if shape(x['geometry']).intersects(box(25, 35, 46, 43))]
ltree = STRtree(lakes)
ldj = json.load(open(DL + 'ne_10m_land.geojson'))
LAND = unary_union([shape(x['geometry']).buffer(0).intersection(box(24, 34, 47, 44)) for x in ldj['features'] if shape(x['geometry']).intersects(box(24, 34, 47, 44))])
from shapely.prepared import prep
LANDp = prep(LAND)
# --- nehirler
rv = json.load(open(DL + 'ne_10m_rivers_lake_centerlines.geojson'))
rivers = [(x['properties'].get('name') or '', shape(x['geometry'])) for x in rv['features'] if shape(x['geometry']).intersects(box(25, 35, 46, 43))]
# --- yollar (NE)
rdj = json.load(open(DL + 'ne_10m_roads.geojson'))
roads = [shape(x['geometry']) for x in rdj['features'] if x['properties'].get('sov_a3') == 'TUR' or shape(x['geometry']).intersects(TR)]
roads = [r for r in roads if r.intersects(TR)]
# --- faylar
fl = json.load(open(DL + 'faults.geojson'))
faults = []
for x in fl['features']:
    g = shape(x['geometry'])
    if not g.intersects(box(25, 35, 46, 43)): continue
    sr = x['properties'].get('net_slip_rate') or ''
    try: v = float(sr.strip('()').split(',')[0])
    except Exception: v = 0.5
    faults.append((x['properties'].get('name') or '', v, g))
# projeksiyonlu fay çizgileri (km)
from shapely.ops import transform
fproj = [(n, v, transform(lambda X, Y, z=None: (X*KX, Y*KY), g)) for n, v, g in faults]
ftree = STRtree([g for _, _, g in fproj])

# --- santraller
plants = [r for r in csv.DictReader(open(DL + 'plants.csv')) if r['country'] == 'TUR']
# --- havalimanları
airports = [r for r in csv.DictReader(open(DL + 'airports.csv')) if r['iso_country'] == 'TR' and r['type'] in ('large_airport', 'medium_airport')]
# --- limanlar
po = json.load(open(DL + 'ne_10m_ports.geojson'))
ports = [x for x in po['features'] if TR.buffer(0.15).contains(shape(x['geometry']))]
# --- il merkezleri
pp = json.load(open(DL + 'ne_10m_populated_places.geojson'))
caps = {}
for x in pp['features']:
    p = x['properties']
    if p.get('ADM0_A3') != 'TUR': continue
    if p.get('FEATURECLA') in ('Admin-1 capital', 'Admin-0 capital'):
        pt = shape(x['geometry'])
        for i in ptree.query(pt):
            if pgeoms[i].contains(pt) or pgeoms[i].distance(pt) < 0.02: caps[provs[i][0]] = (pt.x, pt.y, p['NAME'])

# --- ızgara (pointy-top, odd-r)
W = math.sqrt(3) * S; H = 1.5 * S
lon0, lon1, lat0, lat1 = 25.4, 45.2, 35.6, 42.4
x0, y0 = proj(lon0, lat1)  # sol üst
x1, y1 = proj(lon1, lat0)
cols = int((x1 - x0) / W) + 2; rows = int((y0 - y1) / H) + 2
TRb = TR.buffer(0.6)
cells = []
for r in range(rows):
    for q in range(cols):
        cx = x0 + q * W + (W / 2 if r % 2 else 0); cy = y0 - r * H
        lon, lat = unproj(cx, cy)
        pt = Point(lon, lat)
        if not TRb.contains(pt): continue
        z = elev(lon, lat)
        prov = None
        for i in ptree.query(pt):
            if pgeoms[i].contains(pt): prov = provs[i][0]; break
        lake = any(lakes[i].contains(pt) for i in ltree.query(pt))
        if prov is None and not lake and TR.distance(pt) < 0.03 and z > 0:
            # kenar boşluğu: en yakın ile ata
            d = [(pgeoms[i].distance(pt), provs[i][0]) for i in ptree.query(pt.buffer(0.05))]
            if d: prov = min(d)[1]
        cells.append(dict(r=r, q=q, lon=lon, lat=lat, z=z, p=prov, lake=lake, land=bool(prov) or LANDp.contains(pt)))

land = [c for c in cells if c['p'] and not c['lake']]
print('S', S, 'toplam', len(cells), 'TR kara', len(land), 'göl', sum(c['lake'] and c['p'] is not None for c in cells), 'cols', cols, 'rows', rows)
if '--count' in sys.argv: sys.exit()

idx = {(c['r'], c['q']): i for i, c in enumerate(cells)}
def nbrs(r, q):
    d = [(0,1),(0,-1),(-1,0),(-1,1),(1,0),(1,1)] if r % 2 else [(0,1),(0,-1),(-1,-1),(-1,0),(1,-1),(1,0)]
    return [idx.get((r+a, q+b)) for a, b in d]

# eğim
for c in cells:
    zs = [cells[j]['z'] for j in nbrs(c['r'], c['q']) if j is not None]
    c['slope'] = (max(zs + [c['z']]) - min(zs + [c['z']])) if zs else 0

# kıyı mesafesi için deniz hücreleri
def is_water(c): return c['lake'] or (c['p'] is None and not c['land'])

# nehir hücreleri
rset = {}
for name, g in rivers:
    for seg in (g.geoms if hasattr(g, 'geoms') else [g]):
        L = seg.length; n = max(2, int(L / 0.04))
        for k in range(n + 1):
            p = seg.interpolate(k / n, normalized=True)
            cx, cy = proj(p.x, p.y)
            rr = round((y0 - cy) / H)
            qq = round((cx - x0 - (W / 2 if rr % 2 else 0)) / W)
            j = idx.get((rr, qq))
            if j is not None and cells[j]['p']: rset[j] = name
rdset = set()
for g in roads:
    for seg in (g.geoms if hasattr(g, 'geoms') else [g]):
        L = seg.length; n = max(2, int(L / 0.04))
        for k in range(n + 1):
            p = seg.interpolate(k / n, normalized=True)
            cx, cy = proj(p.x, p.y)
            rr = round((y0 - cy) / H); qq = round((cx - x0 - (W / 2 if rr % 2 else 0)) / W)
            j = idx.get((rr, qq))
            if j is not None and cells[j]['p']: rdset.add(j)

def cell_of(lon, lat):
    cx, cy = proj(lon, lat)
    rr = round((y0 - cy) / H); qq = round((cx - x0 - (W / 2 if rr % 2 else 0)) / W)
    best = None
    for a in range(-1, 2):
        for b in range(-1, 2):
            j = idx.get((rr + a, qq + b))
            if j is None or not cells[j]['p'] or cells[j]['lake']: continue
            c = cells[j]; X, Y = proj(c['lon'], c['lat']); d = (X - cx) ** 2 + (Y - cy) ** 2
            if best is None or d < best[0]: best = (d, j)
    return best[1] if best else None

feat = {}  # j -> dict
def addf(j, k, v):
    if j is None: return
    feat.setdefault(j, {}).setdefault(k, []).append(v)
FUEL = {'Solar':'güneş','Hydro':'hidro','Coal':'kömür','Gas':'doğalgaz','Geothermal':'jeotermal','Wind':'rüzgâr','Oil':'petrol','Nuclear':'nükleer'}
for p in plants:
    addf(cell_of(float(p['longitude']), float(p['latitude'])), 'pw', [p['name'], FUEL.get(p['primary_fuel'], p['primary_fuel']), round(float(p['capacity_mw']))])
for a in airports:
    addf(cell_of(float(a['longitude_deg']), float(a['latitude_deg'])), 'ap', [a['name'], 1 if a['type'] == 'large_airport' else 0])
for x in ports:
    g = shape(x['geometry']); addf(cell_of(g.x, g.y), 'pt', x['properties']['name'])

# fay mesafesi + kayma hızı
for i, c in enumerate(cells):
    if not c['p']: continue
    X, Y = proj(c['lon'], c['lat']); P = Point(X, Y)
    best = (999, 0, '')
    for k in ftree.query(P.buffer(60)):
        n, v, g = fproj[k]; d = g.distance(P)
        if d < best[0]: best = (d, v, n)
    c['fd'], c['fv'], c['fn'] = best

# arazi sınıfı
def terrain(c):
    if c['lake']: return 'gol'
    if c['p'] is None: return 'yabanci' if c['land'] else 'deniz'
    z, s, reg = c['z'], c['slope'], REG[c['p']]
    if z > 2600: return 'zirve'
    if z > 1900 or s > 900: return 'dag'
    coastal = any(j is not None and is_water(cells[j]) and not cells[j]['lake'] for j in nbrs(c['r'], c['q']))
    forest = False
    if reg == 'Karadeniz' and z < 1900: forest = True
    if reg == 'Marmara' and c['lat'] > 40.6 and c['lon'] > 27.6 and z > 80: forest = True
    if reg in ('Akdeniz', 'Ege') and 350 < z < 1800 and s > 250: forest = True
    if reg == 'Doğu Anadolu' and c['p'] in ('Artvin', 'Ardahan') and z < 1900: forest = True
    if s > 450 or z > 1500:
        return 'orman_tepe' if forest else 'tepe'
    if forest: return 'orman'
    if coastal and z < 250 and s < 450: return 'kiyi'
    if reg in ('İç Anadolu',) or (reg == 'Doğu Anadolu' and z > 1300): return 'bozkir'
    if reg == 'Güneydoğu Anadolu' and z < 900: return 'step'
    return 'ova'
for c in cells: c['t'] = terrain(c)

# il bazlı
P = {}
for n, g in provs:
    lon, lat = (caps[n][0], caps[n][1]) if n in caps else (g.centroid.x, g.centroid.y)
    ci = cell_of(lon, lat)
    area = transform(lambda X, Y, z=None: (X*KX, Y*KY), g).area
    P[n] = dict(n=n, reg=REG[n], pop=POP[n], gdp=GDP[n], uni=UNI[n], cap=ci, capn=caps[n][2] if n in caps else n, area=round(area))
print('merkez bulunamayan', [n for n in P if P[n]['cap'] is None])

T = ['deniz','gol','yabanci','kiyi','ova','bozkir','step','orman','tepe','orman_tepe','dag','zirve']
out = dict(meta=dict(S=S, W=W, H=H, cols=cols, rows=rows, x0=x0, y0=y0, kx=KX, ky=KY), T=T,
           cells=[], prov=list(P.values()))
pnames = [p['n'] for p in out['prov']]; pi = {n: i for i, n in enumerate(pnames)}
for i, c in enumerate(cells):
    row = [c['r'], c['q'], T.index(c['t']), pi[c['p']] if c['p'] else -1, int(round(c['z']))]
    if c['p'] and not c['lake']:
        row += [round(c['fd']), round(c['fv'], 1), 1 if i in rset else 0, 1 if i in rdset else 0]
    out['cells'].append(row)
out['feat'] = {str(k): v for k, v in feat.items()}
out['rivers'] = {str(k): v for k, v in rset.items() if v}
out['src'] = [
 ['İl sınırları', 'cihadturhan/tr-geojson (GitHub)', ''],
 ['Rakım', 'NOAA ETOPO1, 10 açı-dakika (fatiando-data)', '2009'],
 ['Göller, nehirler, limanlar, yollar, il merkezleri', 'Natural Earth 1:10m', '5.x'],
 ['Diri faylar ve kayma hızı', 'GEM Global Active Faults Database', '2019'],
 ['Enerji santralleri', 'WRI Global Power Plant Database (Türkiye kapsamı kısmi: 163 santral)', '2021'],
 ['Havalimanları', 'OurAirports', '2026'],
 ['İl nüfusu', 'TÜİK ADNKS (Rudaw derlemesi)', '2025'],
 ['Kişi başı GSYH ($)', 'TÜİK İl Bazında GSYH (Habertürk derlemesi)', '2024'],
 ['Üniversite sayısı', 'univeriler.com (YÖK listesi)', '2025'],
]
json.dump(out, open('/home/claude/game/data.json', 'w'), ensure_ascii=False, separators=(',', ':'))
print('yazıldı', len(out['cells']), 'feat', len(feat), 'nehir hücre', len(rset), 'yol hücre', len(rdset))
import collections; print(collections.Counter(c['t'] for c in cells))
