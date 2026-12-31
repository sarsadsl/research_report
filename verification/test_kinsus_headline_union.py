"""Synthetic scope fixture: amounts are test-only, not issuer facts."""
import unittest,json,copy
from verification.generic_review_context import _kinsus_headline_dependency_union
from verification.kinsus_scanned_income import SOURCES
from verification.hashing import sha256_text
Q='kinsus-3189-official-2026q3';P='kinsus-3189-official-2025q3';N='official-monthly-twse';S='official-month-history-twse-2026-09'
class TestHeadlineUnion(unittest.TestCase):
    def fixture(self):
        def row(s,excerpt,pages,h):return {'id':s,'available':True,'restricted':False,'evidenceClass':'official','excerpt':excerpt,'fileSha256':h,'citedExcerptSha256':sha256_text(excerpt),'citedPdfPages':pages}
        def eps_page(n,roc,num,shares,eps):return f'[Page {n}]\n(1)基本每股盈餘\n{roc}.07.01~\n{roc}.09.30 {roc-1}.07.01~\n利(仟元)\n${num:,} $1 $2 $3\n股數(仟股)\n{shares:,} 1 2 3\n基本每股盈餘(元) ${eps:.2f} $0.1 $0.2 $0.3\n(2)稀釋每股盈餘'
        sept='September original row';scanned='[Page 7]\n4000 Revenue: 7000';segments='[Page 78]\n載板部門 光學部門 調整及銷除 合併\n115.07.01~115.09.30\n來自外部客戶收入 $800 $200 $- $1,000';q=eps_page(53,115,4000,1000,4.0)+'\n'+segments+'\n'+scanned
        nov='Official exchange issuer row:\n'+json.dumps({'公司代號':'3189','資料年月':'11511','累計營業收入-當月累計營收':'9000','累計營業收入-前期比較增減(%)':'1.2345'},ensure_ascii=False)
        sources={Q:row(Q,q,[7,53,78],SOURCES[Q][0]),P:row(P,eps_page(54,114,1000,1000,1.0),[54],SOURCES[P][0]),S:row(S,sept,[],'a'*64),N:row(N,nov,[],'b'*64)};comparison={'sources':{Q:row(Q,scanned,[7],SOURCES[Q][0]),S:sources[S],N:sources[N]}}
        def actual(period,sid,n,num,eps):return {'period':period,'eps':eps,'revenue':1,'sourceIds':[sid],'epsCalculation':{'basis':'basic','numerator':{'sourceId':sid,'location':f'PDF p.{n}; {period}; basic-EPS note','value':num},'denominator':{'sourceId':sid,'location':f'PDF p.{n}; {period}; basic-EPS note','value':1000}}}
        p={'dashboard':{'monthlyRevenue':{'focusYear':2026,'cumulativeThroughMonth':11,'reportedCumulative':9000,'reportedCumulativeYoy':1.23}},'actuals':[actual('2025Q3',P,54,1000,1),actual('2026Q3',Q,53,4000,4)],'segments':[{'period':'2026Q3','segment':name,'revenue':amt,'share':share,'sourceIds':[Q],'isEstimate':False,'scale':'million'} for name,amt,share in [('載板部門',.8,80),('光學部門',.2,20)]]}
        return p,sources,{N:{'coveredPeriods':['2026-11']}},comparison
    def test_full_union(self):
        a=self.fixture();u=_kinsus_headline_dependency_union(*a);self.assertEqual(set(u),{Q,P,N,S});self.assertEqual(u[Q]['citedPdfPages'],[7,53,78]);self.assertEqual(u[P]['citedPdfPages'],[54]);self.assertIn(a[3]['sources'][Q]['excerpt'],u[Q]['excerpt'])
    def final_fixture(self):
        names={x:'kinsus-3189-'+x for x in (N,S)}
        def rename(x):
            if isinstance(x,dict):return {names.get(k,k):rename(v) for k,v in x.items()}
            if isinstance(x,list):return [rename(v) for v in x]
            return names.get(x,x) if isinstance(x,str) else x
        return tuple(rename(x) for x in self.fixture())
    def test_final_namespace(self):
        a=self.final_fixture();u=_kinsus_headline_dependency_union(*a)
        self.assertEqual(set(u),{Q,P,'kinsus-3189-'+N,'kinsus-3189-'+S})
        self.assertEqual(u[Q]['citedPdfPages'],[7,53,78])
    def test_ambiguous_final_namespace(self):
        a=self.final_fixture();a[1][S]=a[1]['kinsus-3189-'+S]
        with self.assertRaises(AssertionError):_kinsus_headline_dependency_union(*a)
    def test_no_future_period(self):
        a=self.fixture();a[0]['dashboard']['monthlyRevenue']['cumulativeThroughMonth']=9
        with self.assertRaises(AssertionError):_kinsus_headline_dependency_union(*a)
    def test_wrong_eps_column(self):
        a=self.fixture();e=a[1][Q];e['excerpt']=e['excerpt'].replace('$4,000 $1','$1 $4,000');e['citedExcerptSha256']=sha256_text(e['excerpt'])
        with self.assertRaises(AssertionError):_kinsus_headline_dependency_union(*a)
    def test_wrong_segment_column(self):
        a=self.fixture();e=a[1][Q];e['excerpt']=e['excerpt'].replace('$800 $200','$200 $800');e['citedExcerptSha256']=sha256_text(e['excerpt'])
        with self.assertRaises(AssertionError):_kinsus_headline_dependency_union(*a)
    def test_wrong_source_digest(self):
        a=self.fixture();a[1][Q]['fileSha256']='0'*64
        with self.assertRaises(AssertionError):_kinsus_headline_dependency_union(*a)
    def test_no_comparison_source_replaced(self):
        a=self.fixture();a[3]['sources'].pop(S)
        with self.assertRaises(AssertionError):_kinsus_headline_dependency_union(*a)
if __name__=='__main__':unittest.main()
