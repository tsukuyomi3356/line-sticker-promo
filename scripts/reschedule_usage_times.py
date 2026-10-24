"""User-authorized existing-post time edits; durable intents and no mutation retries."""
import base64,json,os,sys
from pathlib import Path
from datetime import timedelta
import buffer_reserve_daily as b

TRANSACTIONS='ledger/time-revisions-2026-10-24.json'
def persist_transactions(rows):
    url='https://api.github.com/repos/'+b.REPO+'/contents/'+TRANSACTIONS
    sha=None
    try: sha=b.http(url+'?ref='+b.BRANCH,token=os.environ['GITHUB_TOKEN'])['sha']
    except b.HTTPError as exc:
        if exc.code!=404:raise
    data={'message':'Persist authorized reservation time revision','branch':b.BRANCH,'content':base64.b64encode(json.dumps(rows,ensure_ascii=False,indent=2).encode()).decode()}
    if sha:data['sha']=sha
    b.http(url,data,os.environ['GITHUB_TOKEN'],'PUT')
def lunch_pair(a,c):
    a,c=sorted([a,c]);return a.hour==c.hour==12 and 0<=a.minute<=10 and 30<=c.minute<=40 and a.date()==c.date()
def spacing(posts,cid,pid,due):
    for p in posts:
        if p['id']==pid or p['channelId']!=cid or not p.get('dueAt') or p['status'] not in ('scheduled','sent','sending'):continue
        other=b.stamp(p['dueAt'])
        b.check(abs((due-other).total_seconds())>3600 or lunch_pair(due,other),'Time conflict outside authorized lunch pair')
def main():
    op=json.loads(Path('operations/usage-times-20261024.json').read_text())
    b.check(op['date']==str(b.now().date()) and op['approved'] is True,'Wrong day or missing approval')
    mapped=b.channels();posts=[]
    for oid in set(x[0] for x in mapped.values()):posts.extend(b.history(oid))
    journal,_=b.remote_journal();byid={e['post_id']:e for e in journal['posts']}
    planned={r['post_id']:r['scheduled_at'] for r in op['revisions']}
    final=[dict(p,dueAt=planned.get(p['id'],p.get('dueAt'))) for p in posts]
    for r in op['revisions']:
        e=byid[r['post_id']];cid=mapped[e['service']][1]
        spacing(final,cid,r['post_id'],b.stamp(r['scheduled_at']))
    try:
        raw=b.http('https://api.github.com/repos/'+b.REPO+'/contents/'+TRANSACTIONS+'?ref='+b.BRANCH,token=os.environ['GITHUB_TOKEN'])
        tx=json.loads(base64.b64decode(raw['content']))
    except b.HTTPError as exc:
        if exc.code!=404:raise
        tx=[]
    for r in op['revisions']:
        pid=r['post_id'];e=byid[pid];due=b.stamp(r['scheduled_at']);cid=mapped[e['service']][1]
        current=b.get_post(pid)
        desired=dict(e,scheduled_at=r['scheduled_at'])
        prior=next((x for x in tx if x['post_id']==pid),None)
        if b.verify(current,desired,cid):
            if prior:prior['state']='verified';persist_transactions(tx)
            e['scheduled_at']=r['scheduled_at'];b.persist(journal)
            print('TIME_ALREADY_VERIFIED='+json.dumps(r,ensure_ascii=False),flush=True);continue
        b.check(prior is None,'Prior time mutation uncertain; do not resend')
        b.check(b.verify(current,e,cid),'Original post changed or already published; stop')
        b.check(due>b.now()+timedelta(minutes=10) and due.date()==b.now().date(),'No safe same-day future slot')
        oid=mapped[e['service']][0]
        q='query {posts(first:100,input:{organizationId:'+json.dumps(oid)+',filter:{channelIds:['+json.dumps(cid)+'],status:[scheduled]}}) {edges{node{id text dueAt channelId status}} pageInfo{hasNextPage}}}'
        live=b.gql(q)['posts'];b.check(not live['pageInfo']['hasNextPage'],'Incomplete scheduled queue')
        # Include sent posts from initial complete history and live future queue.
        fresh=[p for p in posts if p['status']=='sent']+[x['node'] for x in live['edges']]
        spacing(fresh,cid,pid,due)
        row=dict(r,state='attempting',old_scheduled_at=e['scheduled_at']);tx.append(row);persist_transactions(tx)
        edit={'id':pid,'mode':'customScheduled','dueAt':due.isoformat(),'saveToDraft':False,'schedulingType':'automatic'}
        result=b.gql('mutation {editPost(input:'+json.dumps(edit).replace('"id":','id:').replace('"mode": "customScheduled"','mode:customScheduled').replace('"dueAt":','dueAt:').replace('"saveToDraft":','saveToDraft:').replace('"schedulingType": "automatic"','schedulingType:automatic')+') {... on PostActionSuccess {post {id}} ... on MutationError {message}}}')['editPost']
        b.check(result.get('post',{}).get('id')==pid,'Time edit rejected or uncertain; hold')
        after=b.get_post(pid);b.check(b.verify(after,desired,cid),'Time readback mismatch; hold')
        e['scheduled_at']=r['scheduled_at'];e['time_reason']=r['reason'];b.persist(journal)
        row['state']='verified';persist_transactions(tx)
        posts=[after if p['id']==pid else p for p in posts]
        print('TIME_REVISION_VERIFIED='+json.dumps(dict(r,status=after['status'],text=after['text'],assets=after['assets']),ensure_ascii=False),flush=True)
if __name__=='__main__':
    try:main()
    except Exception as exc:
        print('TIME_REVISION_SAFE_STOP='+str(exc)[:200],flush=True);sys.exit(1)
