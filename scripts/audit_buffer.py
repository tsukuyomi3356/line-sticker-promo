import json
from pathlib import Path
from buffer_reserve_daily import channels, history, stamp, now, check, verify, lunch_pair
mapped=channels(); posts=[]
for service,(oid,cid) in mapped.items():
    live=history(oid,live_channel=cid);posts.extend(live)
    daily=[p for p in live if p.get('dueAt') and stamp(p['dueAt']).date()==now().date()]
    for p in daily: print('BUFFER_AUDIT='+json.dumps(p,ensure_ascii=False),flush=True)
    times=sorted(stamp(p['dueAt']) for p in daily if p['status'] in ('scheduled','sent','sending'))
    check(all((b-a).total_seconds()>=3600 or lunch_pair(a,b) for a,b in zip(times,times[1:])),'Adjacent gap is below 60 minutes outside lunch exception')
j=json.loads(Path('ledger/reservations-'+str(now().date())+'.json').read_text())
for e in j['posts']:
    if e.get('service') not in mapped:
        continue  # Historical X entries are retained, not audited against a disconnected channel.
    p=[p for p in posts if p['id']==e.get('post_id')]
    check(len(p)==1,'Missing/duplicate ledger post ID')
    p=p[0]
    check(p['text']==e['text'] and p['channelId']==mapped[e['service']][1],'Ledger content mismatch')
    check(p['status'] in ('scheduled','sent'),'Unexpected status')
    check(len(p.get('assets',[]))==1 and p['assets'][0]['mimeType'].startswith('image/'),'Missing image')
    if p['status']=='scheduled': check(verify(p,e,p['channelId']),'Scheduled readback mismatch')
print('THREADS_LEDGER_AUDIT_PASSED='+str(sum(e.get('service') in mapped for e in j['posts'])),flush=True)
