# Shared config loader, exec'd by every script:  exec(open('scripts/_cfg.py').read())
# Defines cfg (global settings merged with the selected city), CITY and OUT (the city's data folder).
import os, yaml
_c = yaml.safe_load(open('config.yaml'))
CITY = os.environ.get('CITY', _c['cities'][0]['id'])
_city = next(x for x in _c['cities'] if x['id'] == CITY)
cfg = {**{k: v for k, v in _c.items() if k != 'cities'}, **_city}
OUT = f'data/{CITY}/'
os.makedirs(OUT, exist_ok=True)
from pyproj import Transformer as _T
DX, DY = _T.from_crs(4326, 3035, always_xy=True).transform(cfg['destinations'][0]['lon'], cfg['destinations'][0]['lat'])  # primary destination, EPSG:3035
