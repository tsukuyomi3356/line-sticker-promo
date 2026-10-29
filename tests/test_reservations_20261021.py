import importlib.util,unittest
from datetime import datetime
from pathlib import Path
s=importlib.util.spec_from_file_location('writer',Path(__file__).resolve().parents[1]/'scripts/buffer_reserve_daily.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class Safety(unittest.TestCase):
 def setUp(self):
  self.e={'text':'hello https://line.me/S/sticker/12345678','scheduled_at':'2026-10-21T18:00:00+09:00','image_url':'https://example.com/image.jpg','service':'x'}
  self.p={'id':'a','text':self.e['text'],'dueAt':'2026-10-21T09:00:00Z','channelId':'c','status':'scheduled','assets':[{'id':'img','mimeType':'image/jpeg','source':self.e['image_url']}]}
 def test_exact_readback(self):self.assertTrue(m.verify(self.p,self.e,'c'))
 def test_missing_image(self):self.p['assets']=[];self.assertFalse(m.verify(self.p,self.e,'c'))
 def test_wrong_status(self):self.p['status']='sent';self.assertFalse(m.verify(self.p,self.e,'c'))
 def test_wrong_text(self):self.p['text']='different';self.assertFalse(m.verify(self.p,self.e,'c'))
 def test_wrong_channel(self):self.assertFalse(m.verify(self.p,self.e,'other'))
 def test_same_product_other_url(self):self.p['text']='https://store.line.me/stickershop/product/12345678/ja';self.assertTrue(m.conflicts([self.p],'c','12345678',m.stamp('2026-10-21T23:00:00+09:00')))
 def test_spacing_under_hour(self):self.assertTrue(m.conflicts([self.p],'c','87654321',m.stamp('2026-10-21T18:49:00+09:00')))
 def test_spacing_exact_hour(self):self.assertFalse(m.conflicts([self.p],'c','87654321',m.stamp('2026-10-21T19:00:00+09:00')))
 def test_sent_today_duplicate(self):self.p['status']='sent';self.assertTrue(m.conflicts([self.p],'c','12345678',m.stamp('2026-10-21T23:00:00+09:00')))
 def test_prior_day_not_permanent_ban(self):self.p['status']='sent';self.p['dueAt']='2026-10-20T09:00:00Z';self.assertFalse(m.conflicts([self.p],'c','12345678',m.stamp('2026-10-21T18:00:00+09:00')))
if __name__=='__main__':unittest.main()
