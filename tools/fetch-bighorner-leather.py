import urllib.request,json,hashlib
from pathlib import Path
r=Path(r'D:/code/ttwvr-seated-controls/assets/bighorner-tack/materials/source');r.mkdir(parents=True,exist_ok=True)
req=urllib.request.Request('https://api.polyhaven.com/files/brown_leather',headers={'User-Agent':'FilthyCasuals-asset-import/1.0 (local art development)'})
data=json.load(urllib.request.urlopen(req,timeout=30));manifest=[]
for channel in ['Diffuse','nor_gl']:
 item=data[channel]['1k']['png'];dest=r/(channel+'.png');dest.write_bytes(urllib.request.urlopen(urllib.request.Request(item['url'],headers={'User-Agent':'FilthyCasuals-asset-import/1.0'}),timeout=30).read());manifest.append({'channel':channel,'url':item['url'],'sha256':hashlib.sha256(dest.read_bytes()).hexdigest()})
(r/'provenance.json').write_text(json.dumps({'asset':'Brown Leather','author':'Rob Tuytel','source':'https://polyhaven.com/a/brown_leather','license':'CC0-1.0','licenseUrl':'https://polyhaven.com/license','files':manifest},indent=2));print(manifest)
