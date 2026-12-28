import unittest, json, copy
from pathlib import Path
from verification.recompute import recompute_eps_checks
class MicronPrecisionTest(unittest.TestCase):
 def setUp(self):
  self.pkg=json.loads((Path(__file__).resolve().parents[1]/'scripts/fixtures/micron-public-issuer-facts.json').read_text(encoding='utf8'))['researchPackage']
  self.idx=next(i for i,r in enumerate(self.pkg['actuals']) if r['period']=='2027Q1')
 def status(self):return next(c['status'] for c in recompute_eps_checks(self.pkg) if c['id']=='actual.eps.fixture-2027q1')
 def test_official_rounding(self):self.assertEqual(self.status(),'PASS')
 def test_no_exception_ordinary(self):del self.pkg['actuals'][self.idx]['epsCalculation']['sourcePrecision'];self.assertEqual(self.status(),'BLOCKED')
 def test_wrong_input(self):self.pkg['actuals'][self.idx]['epsCalculation']['numerator']['value']=47212;self.assertEqual(self.status(),'BLOCKED')
 def test_official_eps_mutation(self):self.pkg['actuals'][self.idx]['eps']=41.20;self.assertEqual(self.status(),'BLOCKED')
 def test_wrong_source_hash(self):self.pkg['sources'][0]['notes']='wrong';self.assertEqual(self.status(),'BLOCKED')
 def test_wrong_period(self):self.pkg['actuals'][self.idx]['period']='2026Q3';self.assertEqual(self.status(),'BLOCKED')
 def test_wrong_basis(self):self.pkg['actuals'][self.idx]['epsCalculation']['accountingBasis']='Non-GAAP';self.assertEqual(self.status(),'BLOCKED')
 def test_wrong_source_url(self):self.pkg['sources'][0]['url']+='?extra';self.assertEqual(self.status(),'BLOCKED')
if __name__=='__main__':unittest.main()