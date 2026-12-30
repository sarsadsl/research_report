"""Synthetic values only; exact issuer adapter must fail closed on altered scope."""
import copy,json,unittest
from verification.generic_review_context import _kinsus_monthly_comparison
from verification.hashing import sha256_text
from verification.kinsus_scanned_income import SOURCES
SEP='official-month-history-twse-2026-09'; NOV='official-monthly-twse'; Q='kinsus-3189-official-2026q3'; V=1234567
class TestKinsusComparison(unittest.TestCase):
    def fixture(self):
        common={'available':True,'restricted':False,'evidenceClass':'official'}
        m='Official MOPS 2026-09 original issuer row, TWD thousands:\n'+json.dumps({'公司代號':'3189','公告累計':f'{V:,}'},ensure_ascii=False)
        q=f'[Page 7] Original scanned consolidated income statement; TWD thousands.\n4000 Revenue: 1,2,{V},3'
        ev={SEP:{**common,'id':SEP,'fileSha256':'1'*64,'excerpt':m,'citedPdfPages':[],'citedExcerptSha256':sha256_text(m)},Q:{**common,'id':Q,'fileSha256':SOURCES[Q][0],'excerpt':q,'citedPdfPages':[7],'citedExcerptSha256':sha256_text(q)},NOV:{**common,'id':NOV}}
        sep={'id':'official-monthly-2026-09','sourceIds':[SEP],'text':f'官方公告本年累計 {V:,} 千元'}; statutory={'id':'bridge-2026ytdq3','sourceIds':[Q],'text':f'財報收入 {V:,} 千元'}; nov={'id':'official-monthly-2026-11','sourceIds':[NOV,Q,SEP],'inputClaimIds':[sep['id'],statutory['id']],'text':f'9月公告 {V:,} 千元，財報 {V:,} 千元，0.000%'}
        pkg={'dashboard':{'estimateNote':f'2026YTDQ3 9月月報公告累計 {V:,} 千元及財報 {V:,} 千元，0.000%'}}
        return pkg,{x['id']:x for x in [sep,statutory,nov]},ev,{SEP:{'coveredPeriods':['2026-09']}},{Q:ev[Q]},{Q:{'2026YTDQ3':{'4000':V}}}
    def test_correct_pair(self):
        args=self.fixture(); out=_kinsus_monthly_comparison(*args); self.assertEqual(set(out['required']),{SEP,Q});self.assertEqual(set(out['sources']),{SEP,NOV,Q})
    def test_wrong_source(self):
        a=self.fixture();a[1]['official-monthly-2026-11']['sourceIds']=[NOV,Q]
        with self.assertRaises(AssertionError):_kinsus_monthly_comparison(*a)
    def test_wrong_dependency(self):
        a=self.fixture();a[1]['official-monthly-2026-11']['inputClaimIds']=['official-monthly-2026-09']
        with self.assertRaises(AssertionError):_kinsus_monthly_comparison(*a)
    def test_wrong_period(self):
        a=self.fixture();a[3][SEP]['coveredPeriods']=['2026-11']
        with self.assertRaises(AssertionError):_kinsus_monthly_comparison(*a)
    def test_wrong_column_amount(self):
        a=self.fixture();a[5][Q]['2026YTDQ3']['4000']=V+100
        with self.assertRaises(AssertionError):_kinsus_monthly_comparison(*a)
    def test_wrong_page(self):
        a=self.fixture();a[4][Q]['citedPdfPages']=[9]
        with self.assertRaises(AssertionError):_kinsus_monthly_comparison(*a)
    def test_excerpt_tamper(self):
        a=self.fixture();a[2][SEP]['excerpt']+=' '
        with self.assertRaises(AssertionError):_kinsus_monthly_comparison(*a)
    def test_source_identity_tamper(self):
        a=self.fixture();a[4][Q]['fileSha256']='2'*64
        with self.assertRaises(AssertionError):_kinsus_monthly_comparison(*a)
    def test_wrong_restricted(self):
        a=self.fixture();a[2][SEP]['restricted']=True
        with self.assertRaises(AssertionError):_kinsus_monthly_comparison(*a)
    def test_wrong_issuer(self):
        a=self.fixture();e=a[2][SEP];e['excerpt']=e['excerpt'].replace('3189','9999');e['citedExcerptSha256']=sha256_text(e['excerpt'])
        with self.assertRaises(AssertionError):_kinsus_monthly_comparison(*a)
    def test_wrong_disclosure(self):
        a=self.fixture();a[0]['dashboard']['estimateNote']='not actual compare'
        with self.assertRaises(AssertionError):_kinsus_monthly_comparison(*a)
if __name__=='__main__':unittest.main()
