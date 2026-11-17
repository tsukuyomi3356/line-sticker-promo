#!/usr/bin/env python3
"""Same-day image reservations with durable write-ahead journal and reconciliation.
A dispatched write requires a tested immutable request. Never retry ambiguous mutations.
"""
import base64, hashlib, html, json, os, re, sys, time, random
from email.utils import parsedate_to_datetime
from datetime import datetime,timedelta
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.error import HTTPError
from zoneinfo import ZoneInfo
from buffer_transport import call as buffer_call, observe_quota, require_quota_budget
JST=ZoneInfo('Asia/Tokyo')
EXPECTED={'threads':'tsukuyomi3356'}  # X disconnected: Threads-only new reservations
BRANCH='feature/safe-daily-promo-20261021'
REPO='tsukuyomi3356/line-sticker-promo'
DAY=os.environ.get('PROMO_DATE',datetime.now(JST).date().isoformat())
JOURNAL='ledger/reservations-'+DAY+'.json'
def check(ok,msg):
    if not ok: raise RuntimeError(msg)
def now(): return datetime.now(JST)
def stamp(s): return datetime.fromisoformat(s.replace('Z','+00:00')).astimezone(JST)
def http(url,payload=None,token=None,method=None):
    headers={'User-Agent':'line-promo-reservation','Accept':'application/json'}
    if token: headers['Authorization']='Bearer '+token
    if payload is not None: headers['Content-Type']='application/json'
    req=Request(url,data=None if payload is None else json.dumps(payload,ensure_ascii=False).encode(),headers=headers,method=method)
    with urlopen(req,timeout=35) as r:
        result=json.load(r)
        if url=='https://api.buffer.com':
            observe_quota(r.headers)
        return result
def gql(q):
    r=buffer_call(q, lambda: http('https://api.buffer.com',{'query':q},os.environ['BUFFER_API_KEY']))
    check(not r.get('errors'),'Buffer GraphQL rejected request')
    return r['data']
THREAD_META='metadata { ... on ThreadsPostMetadata { threadCount thread { text assets {id mimeType source} } } }'
def get_post(post_id):
    return gql('query {post(input:{id:'+json.dumps(post_id)+'}) {id text dueAt channelId status assets {id mimeType source} '+THREAD_META+'}}')['post']
def channels():
    found={s:[] for s in EXPECTED}
    for o in gql('query {account {organizations {id}}}')['account']['organizations']:
        for c in gql('query {channels(input:{organizationId:'+json.dumps(o['id'])+'}) {id name service}}')['channels']:
            s='x' if c['service'] in ('twitter','x') else c['service']
            if s in EXPECTED and c['name'].lstrip('@').lower()==EXPECTED[s]: found[s].append((o['id'],c['id']))
    check(all(len(v)==1 for v in found.values()),'Ambiguous channel mapping')
    return {s:v[0] for s,v in found.items()}
def history(oid, live_channel=None):
    posts=[]; cursor=None; seen=set()
    while True:
        args='first:100,'+('after:'+json.dumps(cursor)+',' if cursor else '')
        filters=''
        if live_channel:
            filters=',filter:{channelIds:['+json.dumps(live_channel)+']}'
        q='query {posts('+args+'input:{organizationId:'+json.dumps(oid)+filters+'}) {edges {node {id text dueAt channelId status assets {id mimeType source} '+THREAD_META+'}} pageInfo {hasNextPage endCursor}}}'
        r=gql(q)['posts']; posts.extend(e['node'] for e in r['edges'])
        if not r['pageInfo']['hasNextPage']: return posts
        cursor=r['pageInfo']['endCursor']
        check(cursor and cursor not in seen and len(posts)<5000,'Incomplete history')
        seen.add(cursor)
def ids(text): return set(re.findall(r'(?:sticker/|product/)(\d+)',text))
def post_texts(p):
    meta=p.get('metadata') or {}
    return '\n'.join([p.get('text',''),p.get('thread_reply','')]+[e.get('text','') for e in meta.get('thread',[])])

CONVERSATION_LAYOUT='conversation_then_catalogue'
def validate_threads_images(p, require_conversation=False):
    # Keep catalogue fields stable; the explicit layout controls display order.
    second=p.get('threads_main_image_url')
    digest=p.get('threads_main_image_sha256','')
    check(isinstance(digest,str) and re.fullmatch(r'[a-f0-9]{64}',digest),
          'Require checksum of Threads image')
    check(isinstance(second,str) and second != p['image_url'], 'Require distinct Threads images')
    layout=p.get('threads_image_layout')
    if layout==CONVERSATION_LAYOUT:
        sid=p['sticker_id']
        pattern=r'https://raw\.githubusercontent\.com/tsukuyomi3356/line-sticker-promo-assets/[a-f0-9]{40}/stamps/conversation-[0-9]{8}-'+sid+r'\.(?:png|jpg)'
        check(re.fullmatch(pattern,second), 'Require immutable trusted conversation image URL')
        ev=p.get('threads_conversation_evidence') or {}
        sources=ev.get('official_sources') or []
        check(ev.get('sticker_id')==sid and ev.get('image_sha256')==digest and
              ev.get('visually_verified') is True and ev.get('reviewed_at_jst') and
              bool(sources) and len(sources)==len(set(sources)) and
              all(x in p.get('official_sources',[]) for x in sources),
              'Conversation image needs verified same-product source evidence')
        hashes=ev.get('source_sha256') or []
        check(len(hashes)==len(sources) and all(isinstance(x,str) and re.fullmatch(r'[a-f0-9]{64}',x) for x in hashes),
              'Conversation source checksums required')
    else:
        check(not require_conversation, 'New requests require conversation_then_catalogue layout')
        check(layout is None and second in p.get('official_sources',[]),
              'Require single sticker belonging to the same verified product')

def threads_image_urls(entry):
    urls=[entry['image_url']]
    if entry.get('threads_main_image_url'):
        urls.append(entry['threads_main_image_url'])
    if entry.get('threads_image_layout')==CONVERSATION_LAYOUT:
        check(len(urls)==2, 'Conversation layout requires two images')
        urls.reverse()
    return urls

def validate(req):
    at=now()
    night=os.environ.get('NEXT_DAY_OPERATION')=='true'
    late_night=night and 0<=at.hour<5 and req['date']==at.date().isoformat()
    target=(at.date() if late_night else at.date()+timedelta(days=1) if night else at.date()).isoformat()
    check(req['date']==DAY==target and (not night or (at.hour,at.minute)>=(22,30) or late_night),
          'Invalid target date or night window')
    six = DAY >= '2026-11-17'
    target_count = 6 if six else 10
    check(isinstance(req.get('products'),list) and
          len(req['products'])==target_count and
          len({p['sticker_id'] for p in req['products']})==target_count,
          'Need required count of unique products')
    if six:
        allowed = ('empathy_humor','conversation_example','work_introduction')
        purposes = [p.get('post_purpose') for p in req['products']]
        check(req.get('version')=='threads_6_v1' and
              all(x in allowed for x in purposes) and
              all(purposes.count(x)==2 for x in allowed),
              'LINE_SIX_MUST_BE_2_HUMOR_2_CONVERSATION_2_INTRODUCTION')
    for p in req['products']:
        sid=p['sticker_id']; check(re.fullmatch(r'\d{7,12}',sid),'Invalid product ID')
        check(p['share_url']=='https://line.me/S/sticker/'+sid,'Sticker share URL mismatch')
        check(p['author_id']=='242076' and p['count'] in (8,16,24,32,40),'Invalid metadata')
        for s in EXPECTED:
            t=p['texts'][s]
            reply=p.get('thread_reply') if s=='threads' else None
            if s=='threads' and DAY>='2026-10-29':
                check(isinstance(reply,str) and reply.strip(),'New Threads posts require a reply')
            if reply:
                check(p['share_url'] not in t and 'https://line.me/S/sticker/' not in t,
                      'Threads parent must not contain the LINE URL')
                check(reply.splitlines()[-1]==p['share_url'],'Thread reply needs final standalone URL')
                check(reply.count(p['share_url'])==1 and reply.count('https://')==1,'Reply should have only one URL')
                check(len(t)<=500 and len(reply)<=500,'Thread element too long')
                check('\n\n' in t and '\n\n' in reply,'Thread paragraphs need blank lines')
            else:
                check('https://line.me/S/sticker/'+sid in t,'Missing product URL')
                check(len(t)<= (140 if s=='x' else 500),'Text too long')
        image_match=re.fullmatch(r'https://raw\.githubusercontent\.com/tsukuyomi3356/line-sticker-promo-assets/[a-f0-9]{40}/stamps/daily-(\d{8})-'+sid+r'\.jpg',p['image_url'])
        check(image_match is not None and image_match.group(1)<=DAY.replace('-',''),'Require immutable trusted image URL')
        if DAY >= '2026-10-29':
            validate_threads_images(p, require_conversation=DAY >= '2026-11-15')
def validate_post_format(product, service):
    if service!='threads': return
    parent=product['texts']['threads']
    reply=product.get('thread_reply')
    evidence=product.get('verified_examples',{})
    if not reply:
        # Legacy request only; previously scheduled content is unchanged.
        parts=parent.split('\n\n')
        check(len(parts)==5 and parts[-1]==product['share_url'],'Require four blocks and final standalone URL')
        lines=parts[1].splitlines()
        words=evidence.get('words',[])
        check(len(lines) in (2,3) and len(words)==len(lines),'Require 2-3 verified example lines')
        check(evidence.get('source')==product['product_url'] and evidence.get('image_sha256')==product['image_sha256'],'Example evidence mismatch')
        check(all(line.endswith('「'+word+'」') and line.index('「')>0 for line,word in zip(lines,words)),'Example words differ from checked images')
        check(str(product['count']) in parts[2] and ('？' in parts[3] or '?' in parts[3]),'Product count or question missing')
        return
    check(product['share_url'] not in parent and 'https://line.me/S/sticker/' not in parent,
          'No LINE URL in Threads parent')
    blocks=parent.split('\n\n')
    check(2<=len(blocks)<=5 and all(b.strip() for b in blocks),
          'Require readable parent paragraphs')
    if DAY >= '2026-11-17':
        check(40 <= len(parent.replace('\\n','')) <= 100 and
              100 <= len(reply.replace('\\n','')) <= 350,
              'LINE_SIX_PARENT_OR_REPLY_LENGTH_INVALID')
    else:
        check(any('？' in b or '?' in b for b in blocks),
              'Parent should invite a natural reply')
    check(reply.splitlines()[-1]==product['share_url'],'Reply needs standalone final URL')
    check(len(reply.split('\n\n'))>=3 and all(b.strip() for b in reply.split('\n\n')),
          'Require readable reply paragraphs')
    words=evidence.get('words',[])
    if evidence.get('method')=='official_description_no_unverified_quotes':
        # Safer than inventing sticker text when only the official description
        # (not individual lettering) has been verified.
        check(words==[] and '「' not in reply and '」' not in reply,
              'No unverified quoted sticker words allowed')
        check(evidence.get('source')==product['product_url'] and
              evidence.get('image_sha256')==product['image_sha256'] and
              isinstance(evidence.get('description_excerpt'),str) and
              len(evidence['description_excerpt'])>=12,
              'Official description evidence required')
        check(str(product['count']) in reply,'Count missing from reply')
        return
    check(2<=len(words)<=3,'Need verified example words')
    check(evidence.get('source')==product['product_url'] and
          evidence.get('image_sha256')==product['image_sha256'],'Example evidence mismatch')
    check(all('「'+w+'」' in reply for w in words),'Verified examples missing from reply')
    check(str(product['count']) in reply,'Count missing from reply')
    check(len(parent)<=500 and len(reply)<=500,'Thread element too long')

def remote_journal():
    url='https://api.github.com/repos/'+REPO+'/contents/'+JOURNAL
    try:
        r=http(url+'?ref='+BRANCH,token=os.environ['GITHUB_TOKEN'])
        return json.loads(base64.b64decode(r['content'])),r['sha']
    except HTTPError as e:
        if e.code!=404: raise
        return {'date':DAY,'posts':[]},None
def persist(j):
    # Retry only the durable journal write, never the Buffer mutation.
    for attempt in range(4):
        old,sha=remote_journal()
        if old==j:
            return
        current={e['key']:e for e in j['posts']}
        check(all(e['key'] in current for e in old.get('posts',[])),
              'Journal changed concurrently; refusing to remove reservations')
        data={'message':'Persist Buffer reservation transaction state','branch':BRANCH,'content':base64.b64encode(json.dumps(j,ensure_ascii=False,indent=2).encode()).decode()}
        if sha:data['sha']=sha
        try:
            http('https://api.github.com/repos/'+REPO+'/contents/'+JOURNAL,data,os.environ['GITHUB_TOKEN'],'PUT')
            return
        except HTTPError as exc:
            if exc.code not in (409,429,500,502,503,504) or attempt==3:
                raise
            time.sleep(2**attempt)

def verify(p,entry,cid):
    basic=(p['channelId']==cid and p['text']==entry['text'] and
           stamp(p['dueAt'])==stamp(entry['scheduled_at']) and p['status']=='scheduled')
    if not basic:return False
    meta=p.get('metadata') or {}
    if entry.get('thread_reply'):
        thread=meta.get('thread') or []
        if meta.get('threadCount')!=2 or len(thread)!=2:return False
        if thread[0].get('text')!=entry['text'] or thread[1].get('text')!=entry['thread_reply']:return False
        if thread[1].get('assets'):return False
        media=thread[0].get('assets') or p.get('assets',[])
    else:
        media=p.get('assets',[])
    expected_urls=threads_image_urls(entry) if entry['service']=='threads' and entry.get('thread_reply') else [entry['image_url']]
    return (len(media)==len(expected_urls) and
            all(str(asset.get('mimeType','')).startswith('image/') and
                asset.get('source')==url for asset,url in zip(media,expected_urls)))

def lunch_pair(a,c):
    a,c=sorted([a,c])
    return a.date()==c.date() and a.hour==c.hour==12 and 0<=a.minute<=10 and 30<=c.minute<=40
def conflicts(posts,cid,sid,due):
    for p in posts:
        if p['channelId']!=cid:continue
        if p['dueAt'] and stamp(p['dueAt']).date()==due.date() and sid in ids(post_texts(p)): return True
        if p['status'] in ('scheduled','sent','sending','buffer') and p['dueAt'] and abs((stamp(p['dueAt'])-due).total_seconds())<3600 and not lunch_pair(stamp(p['dueAt']),due):return True
    return False
def choose_timing(product,service,posts,cid):
    timing=product.get('timing',{}).get(service,{})
    exception=product.get('timing_exception',{})
    fallback=exception.get('cause')=='dedup_candidate_shortage' and bool(exception.get('detail'))
    if timing.get('scheduled_at'):
        due=stamp(timing['scheduled_at'])
        if not conflicts(posts,cid,product['sticker_id'],due):
            return due,timing.get('reason') or '指定時刻を使用。選定理由は未記録（要改善）',False
        check(fallback,'Usage time conflicts; choose a suitable time at least 60 minutes apart')
    else:
        check(fallback,'Specify usage time or documented dedup-candidate shortage fallback')
    check(os.environ.get('NEXT_DAY_OPERATION')!='true','Night operation requires explicit target-day times')
    # Limited exception: preserve ten unique daily products when deduplication
    # leaves no ideal usage-time candidate. Never relax duplicate or API guards.
    due=(now()+timedelta(minutes=15+random.randint(0,5))).replace(second=0,microsecond=0)
    while due.date()==now().date() and conflicts(posts,cid,product['sticker_id'],due):
        due+=timedelta(minutes=random.randint(5,15))
    return due,'重複除外で用途に合う候補が不足し、当日10件を優先した代替配置: '+str(exception['detail']),True

def build_create_mutation(e,cid):
    """Create a single, atomic Buffer reservation. No API calls are made here."""
    check(e.get('service')=='threads','X publishing is disabled: Threads-only reservations')
    fields='text:'+json.dumps(e['text'],ensure_ascii=False)+',channelId:'+json.dumps(cid)+',schedulingType:automatic,mode:customScheduled,dueAt:'+json.dumps(e['scheduled_at'])
    image='{image:{url:'+json.dumps(e['image_url'])+'}}'
    if e['service']=='threads' and e.get('thread_reply'):
        assets=['{image:{url:'+json.dumps(url)+'}}' for url in threads_image_urls(e)]
        root='{text:'+json.dumps(e['text'],ensure_ascii=False)+',assets:['+','.join(assets)+']}'
        response='{text:'+json.dumps(e['thread_reply'],ensure_ascii=False)+'}'
        fields+=',metadata:{threads:{thread:['+root+','+response+']}}'
    else:
        fields+=',assets:['+image+']'
    return 'mutation {createPost(input:{'+fields+'}) {... on PostActionSuccess {post {id text dueAt channelId assets {id mimeType source}}} ... on MutationError {message}}}'

def main():
    req=json.loads(Path(sys.argv[1]).read_text());validate(req)
    mapped=channels(); check(set(mapped)==set(EXPECTED),'Only the expected Threads channel may be scheduled'); posts=[]
    for oid in set(o for o,c in mapped.values()):posts.extend(history(oid))
    check(all(p['status']!='scheduled' or p['dueAt'] for p in posts),'Invalid scheduled timestamp')
    # Revalidate ownership, sale state and exact sticker count before any writes.
    for p in req['products']:
        u=p['product_url']
        check(u=='https://store.line.me/stickershop/product/'+p['sticker_id']+'/ja','Invalid product URL')
        with urlopen(Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=30) as r: source=r.read(2000001).decode()
        check('/stickershop/author/242076/ja' in source and '購入する' in source,'Sale or author unverified')
        title=html.unescape(re.search(r'data-test="sticker-name-title">(.*?)</',source).group(1))
        check(title==p['title'],'Product title changed')
        ev=p.get('verified_examples',{})
        if ev.get('method')=='official_description_no_unverified_quotes':
            check(ev['description_excerpt'] in html.unescape(source),
                  'Official description no longer supports this caption')
        parsed=[json.loads(html.unescape(x)) for x in re.findall(r"data-preview='(.*?)'",source,re.S)]
        pics=[x for x in parsed if '/v1/sticker/' in x.get('staticUrl','')]
        check(len(pics)==p['count'],'Product image count changed')
        with urlopen(p['image_url'],timeout=30) as r:
            blob=r.read(4000001);check(r.status==200 and 'image/jpeg' in r.headers.get('Content-Type','') and 5000<len(blob)<4000000 and blob[:2]==b'\xff\xd8','Invalid public image')
        check(hashlib.sha256(blob).hexdigest()==p['image_sha256'],'Image checksum mismatch')
        if DAY >= '2026-10-29':
            second=p['threads_main_image_url']
            with urlopen(Request(second,headers={'User-Agent':'Mozilla/5.0'}),timeout=30) as response:
                single=response.read(4000001)
                check(response.status==200 and response.headers.get('Content-Type','').startswith('image/')
                      and 1000<len(single)<4000000,'Invalid Threads conversation or legacy sticker image')
            check(hashlib.sha256(single).hexdigest()==p['threads_main_image_sha256'],
                  'Threads image checksum mismatch')
    j,_=remote_journal()
    # Persist the exact evidence/decision alongside the real reservation journal.
    analysis_day=os.environ.get('ANALYSIS_DATE',DAY)
    analysis_path=Path('data/line-optimization')/(analysis_day+'.json')
    if analysis_path.exists():
        analysis=json.loads(analysis_path.read_text())
        check(analysis.get('date')==analysis_day,'Analysis date mismatch')
        previous=j.get('analysis_context')
        context={'reference':str(analysis_path),'decision':analysis['decision'],
                 'sources':analysis['sources'],'missing_sources':analysis['missing_sources'],
                 'experiments':analysis['experiments'],
                 'applied_changes':req.get('analysis_applied_changes',[])}
        # Preserve the context originally used when any reservation already exists.
        if not previous or not j['posts']: j['analysis_context']=context
    # Unknown outcomes remain held across reruns, even if a read returns no match.
    for e in j['posts']:
        # Preserve historical X entries in the ledger without requiring the disconnected X channel.
        if e.get('service') not in EXPECTED:
            continue
        matches=[p for p in posts if (p['id']==e.get('post_id') or
                 (not e.get('post_id') and e['state'] in ('attempting','unknown') and verify(p,e,mapped[e['service']][1])))
                 and p['channelId']==mapped[e['service']][1] and p['text']==e['text'] and (verify(p,e,mapped[e['service']][1]) or (p['status']=='sent' and e['state']=='verified' and (len(p.get('assets',[]))==1 or bool((p.get('metadata') or {}).get('thread')))))]
        if len(matches)==1:
            e.update(state='verified',post_id=matches[0]['id'])
            persist(j)
        elif e['state'] in ('attempting','unknown','created','verified'):
            raise RuntimeError('Unresolved prior mutation; no retry: '+e['key'])
    write=os.environ.get('POSTS_WRITE_ENABLED')=='true'
    night=os.environ.get('NEXT_DAY_OPERATION')=='true'
    if night:
        check(analysis_path.exists(),'Same-day analysis required before next-day reservations')
        check(not any(p['channelId'] in [v[1] for v in mapped.values()] and ((p['status'] in ('scheduled','sending','buffer') and (not p.get('dueAt') or stamp(p['dueAt']).date()<=now().date())) or (p['status'] in ('failed','error') and p.get('dueAt') and stamp(p['dueAt']).date()==now().date())) for p in posts),'Today posts not finished')
    plan=[]
    for s,(oid,cid) in mapped.items():
        waiting=[p for p in posts if p['channelId']==cid and p['status'] in ('scheduled','sending','buffer')]
        daily=[p for p in posts if p['channelId']==cid and p.get('dueAt') and stamp(p['dueAt']).date().isoformat()==DAY and p['status'] in ('scheduled','sent')]
        capacity=min(max(0,10-len(waiting)),max(0,10-len(daily)))
        for p in req['products']:
            key=DAY+':'+s+':'+p['sticker_id']
            if any(e['key']==key for e in j['posts']):continue
            if any(x['channelId']==cid and x.get('dueAt') and stamp(x['dueAt']).date().isoformat()==DAY and p['sticker_id'] in ids(post_texts(x)) for x in posts):continue
            planned_posts=[{'id':x['key'],'channelId':cid,'status':'scheduled','dueAt':x['scheduled_at'],'text':x['text'],'thread_reply':x.get('thread_reply','')} for x in plan if x['service']==s]
            due,time_reason,timing_fallback=choose_timing(p,s,posts+planned_posts,cid)
            if due.date().isoformat()!=DAY or due<=now()+timedelta(minutes=10) or (os.environ.get('NEXT_DAY_OPERATION')=='true' and (due.hour,due.minute)>(22,40)) or capacity<=0:continue
            validate_post_format(p,s)
            entry={'key':key,'service':s,'sticker_id':p['sticker_id'],'title':p['title'],'text':p['texts'][s],'image_url':p['image_url'],'image_sha256':p['image_sha256'],'pattern':p['patterns'][s],'opener':p['openers'][s],'scheduled_at':due.isoformat(),'state':'planned'}
            if s=='threads' and p.get('thread_reply'):
                entry['thread_reply']=p['thread_reply']
                if p.get('threads_main_image_url'):
                    entry['threads_main_image_url']=p['threads_main_image_url']
                    entry['threads_main_image_sha256']=p['threads_main_image_sha256']
                    if p.get('threads_image_layout'):
                        entry['threads_image_layout']=p['threads_image_layout']
                        entry['threads_conversation_evidence']=p['threads_conversation_evidence']
            entry['time_reason']=time_reason
            entry['timing_fallback']=timing_fallback
            plan.append(entry);capacity-=1
    if night:
        for service in EXPECTED:
            existing=sum(e.get('service')==service and e.get('state')=='verified' for e in j['posts'])
            check(existing+sum(e['service']==service for e in plan)==(6 if DAY >= '2026-11-17' else 10),
                  'Incomplete next-day plan or insufficient Buffer capacity')
    print('VALIDATED_PLAN='+json.dumps(plan,ensure_ascii=False),flush=True)
    if not write:print('DRY_RUN_PASSED; no posts created');return
    # Existing Buffer headers fund the 1 create + 1 by-ID readback per
    # intended reservation; no quota-only API request is introduced.
    require_quota_budget(2*len(plan), context='line_preflight')
    # One fixed Actions concurrency group serializes all writers; persist intent before POST.
    # Reuse the complete initial history, then append only exact verified posts.
    for e in plan:
        time.sleep(5+random.uniform(0.5,2))
        check(stamp(e['scheduled_at'])>now()+timedelta(minutes=5),'Reservation time is no longer safely future')
        oid,cid=mapped[e['service']]
        fresh=posts  # Initial snapshot + post-by-ID verified additions.
        check(not conflicts(fresh,cid,e['sticker_id'],stamp(e['scheduled_at'])),'Live duplicate/time conflict')
        check(sum(p['channelId']==cid and p['status'] in ('scheduled','sending','buffer') for p in fresh)<10,'Queue became full')
        e['state']='attempting';j['posts'].append(e);persist(j)
        q=build_create_mutation(e,cid)
        try:
            result=gql(q)['createPost'];created=result.get('post')
        except Exception:
            e['state']='unknown';persist(j);raise RuntimeError('Ambiguous create result held; do not retry')
        if not created:
            e['state']='rejected';persist(j);raise RuntimeError('Buffer rejected reservation')
        e.update(state='created',post_id=created['id'],asset_ids=[a['id'] for a in created.get('assets',[])]);persist(j)
        matches=[get_post(created['id'])]
        check(len(matches)==1 and verify(matches[0],e,cid) and [a['id'] for a in matches[0]['assets']]==e['asset_ids'],'Readback verification failed; hold for investigation')
        e['state']='verified';persist(j)
        posts.append(matches[0])
        print('RESERVATION_VERIFIED='+json.dumps(e,ensure_ascii=False),flush=True)
    print('FINAL_VERIFIED_COUNT='+str(sum(e['state']=='verified' for e in j['posts'])),flush=True)
if __name__=='__main__':
    try:main()
    except Exception as e:
        print('STOPPED_SAFE: '+str(e)[:240],flush=True);sys.exit(1)


