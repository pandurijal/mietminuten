"""Fetch campus polygons from OSM (Nominatim lookup) for destinations that define osm_area. Saved in destinations/ (committed, small)."""
import json, time, urllib.request, urllib.parse
exec(open('scripts/_cfg.py').read())
for d in cfg['destinations']:
    if not d.get('osm_area'): continue
    url='https://nominatim.openstreetmap.org/lookup?'+urllib.parse.urlencode({'osm_ids':d['osm_area'],'format':'geojson','polygon_geojson':1})
    req=urllib.request.Request(url,headers={'User-Agent':'mietminuten-areas/1.0'})
    g=json.load(urllib.request.urlopen(req,timeout=30)); f=g['features'][0]
    assert f['geometry']['type'] in ('Polygon','MultiPolygon'), f['geometry']['type']
    out=f"destinations/{CITY}_{d['id']}.geojson"; json.dump(dict(type='FeatureCollection',features=[dict(type='Feature',properties=dict(name=f['properties'].get('display_name'),osm=d['osm_area'],source='OpenStreetMap contributors (ODbL), via Nominatim lookup'),geometry=f['geometry'])]),open(out,'w'))
    print(d['id'],f['geometry']['type'],out); time.sleep(1.2)
