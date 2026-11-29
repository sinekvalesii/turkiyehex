import json, math
from shapely.geometry import shape, box
d=json.load(open('/home/claude/game/data.json')); m=d['meta']
KX,KY,x0,y0,W,S=m['kx'],m['ky'],m['x0'],m['y0'],m['W'],m['S']
TRB=box(25.6,35.7,44.9,42.2)
gj=json.load(open('/home/claude/geo/tr.json'))
from shapely.ops import unary_union
TR=unary_union([shape(f['geometry']).buffer(0) for f in gj['features']]).buffer(0.05)
def conv(g):
    out=[]
    for s in (g.geoms if hasattr(g,'geoms') else [g]):
        s=s.simplify(0.015)
        pts=[[round(lon*KX-x0+W/2+2,1),round(y0-lat*KY+S+2,1)] for lon,lat in s.coords]
        if len(pts)>1: out.append(sum(pts,[]))
    return out
def grab(fn,filt):
    res=[]
    for f in json.load(open('/home/claude/dl/'+fn))['features']:
        g=shape(f['geometry'])
        if not g.intersects(TRB): continue
        g=g.intersection(TR)
        if g.is_empty: continue
        if g.geom_type not in('LineString','MultiLineString'):
            g=[x for x in getattr(g,'geoms',[]) if x.geom_type in('LineString','MultiLineString')]
            for x in g: res+= [(f['properties'],y) for y in conv(x)]
            continue
        if filt(f['properties']): res+=[(f['properties'],y) for y in conv(g)]
    return res
rv=grab('ne_10m_rivers_lake_centerlines.geojson',lambda p:True)
rd=grab('ne_10m_roads.geojson',lambda p:True)
d['lines']={'riv':[[min(6,p.get('strokeweig') or 1) if isinstance(p.get('strokeweig'),(int,float)) else 1,y] for p,y in rv],
            'road':[[1 if (p.get('type') or '').startswith('Major') else 0,y] for p,y in rd]}
print(len(rv),len(rd),sum(len(y) for _,y in rv)//2,sum(len(y) for _,y in rd)//2)
print(set(p.get('type') for p,_ in rd), list(rv[0][0].keys())[:30])
json.dump(d,open('/home/claude/game/data.json','w'),ensure_ascii=False,separators=(',',':'))
