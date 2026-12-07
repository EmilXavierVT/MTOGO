import csv,gzip,json,math,sys
from pathlib import Path
sys.path.insert(0,str(Path.cwd()/'scripts'))
from loadtest_report import aggregate,timestamp
from loadtest_support import cpu_busy

def memory(value):
 size=value.split('/')[0].strip()
 for suffix,multiplier in [('GiB',1024),('MiB',1),('KiB',1/1024),('B',1/1024**2)]:
  if size.endswith(suffix):return float(size[:-len(suffix)].strip())*multiplier
 raise ValueError(size)
def collect(path):
 path=Path(path);s=json.loads((path/'summary.json').read_text());e=json.loads((path/'environment.json').read_text())
 with gzip.open(path/'requests.csv.gz','rt') as stream:rows=[{**r,'ms':float(r['wall_ms']),'at':timestamp(r['completed_utc'])} for r in csv.DictReader(stream)]
 assert len(rows)==s['total_requests']
 total=aggregate(rows,s['duration_seconds']);assert total['errors']==s['total_failed_requests']
 holds=[]
 for stage in s['stages']:
  if not stage['phase'].startswith('hold_') or not stage.get('reached',True):continue
  a=aggregate([r for r in rows if stage['from']<=r['at']<stage['to']],stage['to']-stage['from']);holds.append({**stage,**a})
 resources=[json.loads(line) for line in (path/'resources.jsonl').read_text().splitlines()]
 peaks={}
 for sample in resources:
  for item in sample['containers']+([sample['generator']] if sample.get('generator',{}).get('CPUPerc') else []):
   name=next((x for x in ['backend','address','db'] if '-'+x+'-' in item['Name']),'generator')
   p=peaks.setdefault(name,{'cpu_percent':0,'memory_mib':0});p['cpu_percent']=max(p['cpu_percent'],float(item['CPUPerc'].rstrip('%')));p['memory_mib']=max(p['memory_mib'],memory(item['MemUsage']))
 guard={'min_available_mib':min(r['available_bytes'] for r in resources)/1024**2,'average_host_cpu_percent':cpu_busy(resources[0],resources[-1]),'all_production_probes_ok':all(r['production_ok'] for r in resources),'samples':len(resources),'peak':peaks}
 compare=[]
 prom=json.loads((path/'prometheus.json').read_text())
 for window,server in zip(s['rolling_5m'],prom):
  assert window['phase']==server['phase']
  logins=[v for v in window['client'] if v['method']=='POST' and v['endpoint']=='/api/auth/login']
  vals={}
  for metric in ['rps','p50_seconds','p95_seconds','p99_seconds']:
   response=server['responses'][metric]['response'];assert response['status']=='success'
   selected=[v for v in response['data']['result'] if v['metric'].get('route')=='/api/auth/login' and v['metric'].get('method')=='POST']
   vals[metric]=float(selected[0]['value'][1]) if len(selected)==1 else None
  compare.append({'phase':window['phase'],'from':server['from_utc'],'to':server['to_utc'],'entirely_in_hold':window['entirely_in_hold'],'client_login':logins[0] if logins else None,'server_login':vals})
 return {'summary':{k:s[k] for k in ['status','started_utc','ended_utc','duration_seconds','max_vus','total_requests','total_failed_requests','raw_samples_truncated','journeys','unfinished_journeys','dataset']},'environment':e,'total':total,'holds':holds,'resources':guard,'comparison':compare}
def finite_json(value):
 if isinstance(value,float) and not math.isfinite(value):return None
 if isinstance(value,dict):return {k:finite_json(v) for k,v in value.items()}
 if isinstance(value,list):return [finite_json(v) for v in value]
 return value
if __name__=='__main__':
 result={Path(p).name:collect(p) for p in sys.argv[1:]};out=Path('.loadtest/compiled-stats-20261207.json');out.write_text(json.dumps(finite_json(result),indent=2,allow_nan=False)+'\n');print('Compiled statistics for',', '.join(result))
