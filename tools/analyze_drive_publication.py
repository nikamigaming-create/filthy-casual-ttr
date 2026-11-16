import json,math,statistics
from pathlib import Path
p=Path(__file__).resolve().parents[1]/'sim-session/drive-publication.jsonl'
rows=[]
for line in p.read_text().splitlines():
 try:rows.append(json.loads(line))
 except json.JSONDecodeError:pass
rates=[]
for a,b in zip(rows,rows[1:]):
 dt=(b['qpc']-a['qpc'])/1e7
 if dt<=0:continue
 rates.append({'publication':b['publication'],'wallDt':dt,'gameDt':b['dt'],'command':b['commandedSpeed'],'scale':b['scale'],**{k:math.dist(a[k],b[k])/69.99125/dt for k in ('actor','root','carrier')},'delta':[b['actor'][i]-a['actor'][i] for i in range(3)]})
print('rows',len(rows),'seconds',(rows[-1]['qpc']-rows[0]['qpc'])/1e7)
for x in sorted(rates,key=lambda x:x['actor'],reverse=True)[:12]:print(x)
for k in ('actor','root','carrier'):
 print(k,'mean',statistics.mean(x[k] for x in rates),'median',statistics.median(x[k] for x in rates),'p95',sorted(x[k] for x in rates)[int(.95*len(rates))])
print('first',rows[:2]);print('last',rows[-2:])
