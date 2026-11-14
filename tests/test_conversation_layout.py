import unittest
from copy import deepcopy
from test_threads_parent_reply import entry, scheduled, IMAGE, SINGLE
import buffer_reserve_daily as b

CHAT='https://raw.githubusercontent.com/tsukuyomi3356/line-sticker-promo-assets/'+'a'*40+'/stamps/conversation-20261114-37582450.jpg'

class ConversationLayout(unittest.TestCase):
    def fixture(self):
        e=entry()
        e.update(sticker_id='37582450',official_sources=[SINGLE],threads_main_image_url=CHAT,
                 threads_main_image_sha256='a'*64,threads_image_layout=b.CONVERSATION_LAYOUT,
                 threads_conversation_evidence={'sticker_id':'37582450','image_sha256':'a'*64,
                    'visually_verified':True,'reviewed_at_jst':'2026-11-14T16:30:00+09:00',
                    'official_sources':[SINGLE],'source_sha256':['b'*64]})
        return e

    def test_mutation_and_readback_agree_on_chat_first(self):
        e=self.fixture()
        b.validate_threads_images(e,require_conversation=True)
        q=b.build_create_mutation(e,'threads-channel')
        self.assertLess(q.index(CHAT),q.index(IMAGE))
        p=scheduled()
        p['metadata']['thread'][0]['assets']=[
            {'id':'chat','mimeType':'image/jpeg','source':CHAT},
            {'id':'list','mimeType':'image/jpeg','source':IMAGE}]
        self.assertTrue(b.verify(p,e,'threads-channel'))
        p['metadata']['thread'][0]['assets'].reverse()
        self.assertFalse(b.verify(p,e,'threads-channel'))

    def test_wrong_product_unreviewed_or_mutable_image_rejected(self):
        for change in ('wrong_product','unreviewed','mutable','bad_source','missing_hash'):
            e=deepcopy(self.fixture())
            if change=='wrong_product': e['threads_conversation_evidence']['sticker_id']='99999999'
            if change=='unreviewed': e['threads_conversation_evidence']['visually_verified']=False
            if change=='mutable': e['threads_main_image_url']=CHAT.replace('a'*40,'main')
            if change=='bad_source': e['threads_conversation_evidence']['official_sources']=['https://example.com/fake.png']
            if change=='missing_hash': e['threads_conversation_evidence']['source_sha256']=[]
            with self.subTest(change=change),self.assertRaises(RuntimeError):
                b.validate_threads_images(e,require_conversation=True)

    def test_legacy_retained_but_new_requests_require_conversation(self):
        e=entry();e['threads_main_image_sha256']='a'*64;e['official_sources']=[SINGLE]
        b.validate_threads_images(e)
        with self.assertRaises(RuntimeError):b.validate_threads_images(e,require_conversation=True)

if __name__=='__main__': unittest.main()
