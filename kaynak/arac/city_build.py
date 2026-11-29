import json, math, sys
import numpy as np, h5py
from shapely.geometry import shape, Point, box, LineString
from shapely.prepared import prep
from shapely.ops import unary_union
from shapely.strtree import STRtree
DL='/home/claude/dl/'
N=96; TILE=0.15  # km
d=json.load(open('/home/claude/game/data.json')); m=d['meta']; KX,KY=m['kx'],m['ky']
gj=json.load(open('/home/claude/geo/tr.json'))
provs=[]
for f in gj['features']:
    n=f['properties']['name']; n='Afyonkarahisar' if n=='Afyon' else n
    provs.append((n,shape(f['geometry']).buffer(0)))
pn=[p['n'] for p in d['prov']]
pp=json.load(open(DL+'ne_10m_populated_places.geojson'))
caps={}
for x in pp['features']:
    p=x['properties']
    if p.get('ADM0_A3')!='TUR' or p.get('FEATURECLA') not in('Admin-1 capital','Admin-0 capital'):continue
    pt=shape(x['geometry'])
    for n,g in provs:
        if g.contains(pt) or g.distance(pt)<0.02: caps[n]=(pt.x,pt.y)
for p in d['prov']:
    if p['n'] not in caps:
        c=d['cells'][p['cap']]; W,H,S=m['W'],m['H'],m['S']
        cx=c[1]*W+(W/2 if c[0]%2 else 0)+m['x0']; cy=m['y0']-c[0]*H
        caps[p['n']]=(cx/KX,cy/KY)
print('caps',len(caps),[n for n in pn if n not in caps])
B=box(25,35,46,43)
land=unary_union([shape(x['geometry']).buffer(0).intersection(B) for x in json.load(open(DL+'ne_10m_land.geojson'))['features'] if shape(x['geometry']).intersects(B)])
LANDp=prep(land)
lakes=unary_union([shape(x['geometry']).buffer(0) for x in json.load(open(DL+'ne_10m_lakes.geojson'))['features'] if shape(x['geometry']).intersects(B)])
LAKEp=prep(lakes)
rivers=[shape(x['geometry']) for x in json.load(open(DL+'ne_10m_rivers_lake_centerlines.geojson'))['features'] if shape(x['geometry']).intersects(B)]
roads=[(x['properties'].get('type') or '',shape(x['geometry'])) for x in json.load(open(DL+'ne_10m_roads.geojson'))['features'] if shape(x['geometry']).intersects(B)]
f=h5py.File(DL+'topo.nc','r');LON=f['longitude'][:];LAT=f['latitude'][:];Z=f['topography'][:].astype(float)
def elev(lon,lat):
    i=(lon-LON[0])/(LON[1]-LON[0]);j=(lat-LAT[0])/(LAT[1]-LAT[0]);i0,j0=int(i),int(j);di,dj=i-i0,j-j0;z=Z[j0:j0+2,i0:i0+2]
    return z[0,0]*(1-di)*(1-dj)+z[0,1]*di*(1-dj)+z[1,0]*(1-di)*dj+z[1,1]*di*dj
def rle(s):
    out=[];i=0
    while i<len(s):
        j=i
        while j<len(s) and s[j]==s[i] and j-i<99: j+=1
        out.append((str(j-i) if j-i>1 else '')+s[i]); i=j
    return ''.join(out)
res={}
only=sys.argv[1:] 
for n in pn:
    if only and n not in only: continue
    lon0,lat0=caps[n]
    half=N*TILE/2
    def tll(ix,iy):  # tile center -> lon,lat ; iy north->south
        x=-half+(ix+0.5)*TILE; y=half-(iy+0.5)*TILE
        return lon0+x/KX, lat0+y/KY
    g=[['b']*N for _ in range(N)]
    for iy in range(N):
        for ix in range(N):
            lo,la=tll(ix,iy); pt=Point(lo,la)
            if not LANDp.contains(pt): g[iy][ix]='a'
            elif LAKEp.contains(pt): g[iy][ix]='c'
    bb=box(lon0-half/KX,lat0-half/KY,lon0+half/KX,lat0+half/KY)
    def raster(geom,fn):
        for s in (geom.geoms if hasattr(geom,'geoms') else [geom]):
            if s.geom_type!='LineString':continue
            L=s.length; k=max(2,int(L/(TILE/KX/2.5)))
            for t in range(k+1):
                p=s.interpolate(t/k,normalized=True)
                ix=int((( p.x-lon0)*KX+half)/TILE); iy=int((half-(p.y-lat0)*KY)/TILE)
                if 0<=ix<N and 0<=iy<N: fn(ix,iy)
    for r in rivers:
        if r.intersects(bb):
            def fr(ix,iy):
                if g[iy][ix]=='b': g[iy][ix]='d'
            raster(r.intersection(bb.buffer(0.01)),fr)
    rd=[['n']*N for _ in range(N)]
    for t,r in roads:
        if r.intersects(bb):
            def fo(ix,iy,t=t):
                if g[iy][ix] in 'bd': rd[iy][ix]='y'
            raster(r.intersection(bb.buffer(0.01)),fo)
    E=[]
    for j in range(9):
        for i in range(9):
            lo=lon0+(-half+i*N*TILE/8)/KX; la=lat0+(half-j*N*TILE/8)/KY
            E.append(int(round(elev(lo,la))))
    terr=''.join(''.join(r) for r in g); road=''.join(''.join(r) for r in rd)
    res[n]={'t':rle(terr),'r':rle(road),'e':E,'sea':terr.count('a'),'riv':terr.count('d'),'rd':road.count('y')}
    print(n,terr.count('c'),res[n]['sea'],res[n]['riv'],res[n]['rd'],len(res[n]['t']),len(res[n]['r']),flush=True)
json.dump(res,open('/home/claude/build/city.json' if not only else '/home/claude/build/city_test.json','w'),separators=(',',':'))
