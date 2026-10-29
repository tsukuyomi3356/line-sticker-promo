import copy,hashlib,html,json,os,sys,tempfile,unittest
from datetime import datetime,timedelta
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import buffer_reserve_daily as b

class Response:
 def __init__(self,data,kind):self.data=data;self.status=200;self.headers={'Content-Type':kind}
 def __enter__(self):return self
 def __exit__(self,*args):pass
 def read(self,n=None):return self.data

class EndToEnd(unittest.TestCase):
 def setUp(self):
  source=Path(__file__).resolve().parents[1]/'requests/daily-2026-10-24.json'
  self.req=json.loads(source.read_text());self.req['date']='2026-10-28';self.blob=b'\xff\xd8'+b'x'*6000
  for i,p in enumerate(self.req['products']):
   p['image_url']=p['image_url'].replace('daily-20261024-','daily-20261028-');p['image_sha256']=hashlib.sha256(self.blob).hexdigest()
   p['verified_examples']={'source':p['product_url'],'image_sha256':p['image_sha256'],'words':['了解','ありがとう']}
   p['texts']['threads']='本文\n\n返事「了解」\nお礼「ありがとう」\n\n'+str(p['count'])+'個\n\nどう？\n\n'+p['share_url']
   p['timing']={s:{'scheduled_at':datetime(2026,10,28,8+i,0,tzinfo=b.JST).isoformat(),'reason':'usage'} for s in ('threads','x')}
  self.temp=tempfile.TemporaryDirectory();self.old=os.getcwd();os.chdir(self.temp.name);self.addCleanup(self.temp.cleanup);self.addCleanup(lambda:os.chdir(self.old))
  Path('request.json').write_text(json.dumps(self.req));Path('data/line-optimization').mkdir(parents=True)
  Path('data/line-optimization/2026-10-27.json').write_text(json.dumps({'date':'2026-10-27','decision':'keep','sources':[],'missing_sources':[],'experiments':[]}))
  self.posts=[];self.journal={'date':'2026-10-28','posts':[]};self.writes=0;self.at=datetime(2026,10,27,23,0,tzinfo=b.JST)
 def url(self,url,*args,**kwargs):
  url=url.full_url if hasattr(url,'full_url') else url
  p=next(p for p in self.req['products'] if p['sticker_id'] in url)
  if url.startswith('https://raw.'):return Response(self.blob,'image/jpeg')
  previews=''.join("<div data-preview='"+html.escape(json.dumps({'staticUrl':'/v1/sticker/'+str(i)}),quote=True)+"'></div>" for i in range(p['count']))
  body='/stickershop/author/242076/ja 購入する <h1 data-test="sticker-name-title">'+html.escape(p['title'])+'</h1>'+previews
  return Response(body.encode(),'text/html')
 def gql(self,q):
  self.writes+=1
  def parse(key):return json.JSONDecoder().raw_decode(q.split(key+':',1)[1])[0]
  post={'id':str(self.writes),'text':parse('text'),'channelId':parse('channelId'),'dueAt':parse('dueAt'),'status':'scheduled','assets':[{'id':'img'+str(self.writes),'mimeType':'image/jpeg','source':parse('url')}]}
  self.posts.append(post);return {'createPost':{'post':copy.deepcopy(post)}}
 def execute(self):
  mapping={'threads':('org','t'),'x':('org','x')}
  with patch.object(b,'DAY','2026-10-28'),patch.object(b,'now',return_value=self.at),patch.dict(os.environ,{'NEXT_DAY_OPERATION':'true','ANALYSIS_DATE':'2026-10-27','POSTS_WRITE_ENABLED':'true'}),patch.object(sys,'argv',['prog','request.json']),patch.object(b,'channels',return_value=mapping),patch.object(b,'history',side_effect=lambda oid,live_channel=None:[copy.deepcopy(p) for p in self.posts if not live_channel or p['channelId']==live_channel]),patch.object(b,'urlopen',side_effect=self.url),patch.object(b,'remote_journal',side_effect=lambda:(self.journal,'sha')),patch.object(b,'persist'),patch.object(b,'gql',side_effect=self.gql),patch.object(b,'get_post',side_effect=lambda pid:copy.deepcopy(next(p for p in self.posts if p['id']==pid))),patch.object(b.time,'sleep'):
   b.main()
 def test_all_posts_verified_and_no_duplicate_on_repeat(self):
  self.execute();self.assertEqual(self.writes,20);self.assertTrue(all(p['state']=='verified' for p in self.journal['posts']));self.execute();self.assertEqual(self.writes,20)
 def test_unfinished_today_causes_no_create(self):
  self.posts.append({'id':'old','text':'old','dueAt':'2026-10-27T22:40:00+09:00','channelId':'t','status':'scheduled','assets':[]})
  with self.assertRaisesRegex(RuntimeError,'Today posts not finished'):self.execute()
  self.assertEqual(self.writes,0)
 def test_occupied_capacity_causes_no_create(self):
  self.posts.append({'id':'old','text':'old','dueAt':'2026-10-28T22:30:00+09:00','channelId':'t','status':'scheduled','assets':[]})
  with self.assertRaisesRegex(RuntimeError,'capacity'):self.execute()
  self.assertEqual(self.writes,0)

 def test_ambiguous_create_is_held_not_retried(self):
  def fail(query):
   self.writes+=1
   raise TimeoutError('unknown result')
  with patch.object(self,'gql',side_effect=fail):
   with self.assertRaisesRegex(RuntimeError,'Ambiguous create result'):self.execute()
  self.assertEqual(self.writes,1);self.assertEqual(self.journal['posts'][0]['state'],'unknown')
  with self.assertRaisesRegex(RuntimeError,'Unresolved prior mutation'):self.execute()
  self.assertEqual(self.writes,1)
