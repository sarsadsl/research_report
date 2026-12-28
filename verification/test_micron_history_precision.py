import unittest,json
from pathlib import Path
from verification.recompute import recompute_eps_checks
ROOT=Path(__file__).resolve().parents[1]
class HistoryPrecisionTests(unittest.TestCase):
 def setUp(self):
  self.p=json.loads((ROOT/'scripts/fixtures/micron-public-issuer-facts.json').read_text(encoding='utf8'))['researchPackage']
  spec=json.loads((ROOT/'scripts/fixtures/micron-raw-history-pins.json').read_text(encoding='utf8'))
  for sid,s in spec['sources'].items():
   if s['coveredPeriods']:self.p['sources'].append(dict(id=sid,evidenceClass='official',url=s['url'],publishedDate=s['asOfDate'],notes='Public original SHA-256 '+s['sha256']))
  for per,z in spec['periods'].items():
   n,d,eps=z['values'];sid=z['sourceId']
   self.p['actuals'].append(dict(id='history-fixture-'+per.lower(),period=per,currency='USD',scale='million',evidenceClass='official',sourceIds=z['flowSources'],eps=eps,**z['financials'],epsCalculation=dict(basis='diluted',accountingBasis='US GAAP consolidated',sourcePrecision='micron-historical-rounded-millions-v1',numerator=dict(kind='dilutedProfitForEPS',value=n,currency='USD',scale='million',sourceId=sid,location=z['numeratorLocation'],label='GAAP NI'),denominator=dict(kind='weightedAverageDilutedShares',value=d,scale='million',sourceId=sid,location=z['denominatorLocation'],label='Weighted diluted shares'),roundingDecimals=2,roundingMode='half-up')))
 def row(self,period):return next(r for r in self.p['actuals'] if r['period']==period)
 def check(self,period):return next(r['status'] for r in recompute_eps_checks(self.p) if r['id']=='actual.eps.history-fixture-'+period.lower())
 def test_all_21(self):self.assertEqual([r['status'] for r in recompute_eps_checks(self.p)],['PASS']*21)
 def test_low_precision(self):self.assertEqual(self.check('2024Q3'),'PASS')
 def test_negative_sign_mutation(self):self.row('2023Q1')['eps']=.18;self.assertEqual(self.check('2023Q1'),'BLOCKED')
 def test_hash(self):
  s=next(r for r in self.p['sources'] if r['id']==self.row('2023Q1')['epsCalculation']['numerator']['sourceId']);s['notes']='wrong';self.assertEqual(self.check('2023Q1'),'BLOCKED')
 def test_wrong_location(self):self.row('2023Q1')['epsCalculation']['denominator']['location']='fake';self.assertEqual(self.check('2023Q1'),'BLOCKED')
 def test_q4_flows_required(self):
  r=self.row('2023Q4');r['sourceIds']=[r['epsCalculation']['numerator']['sourceId']];self.assertEqual(self.check('2023Q4'),'BLOCKED')
 def test_wrong_period_financials(self):self.row('2023Q1')['revenue']+=1;self.assertEqual(self.check('2023Q1'),'BLOCKED')
