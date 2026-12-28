import unittest,copy
from verification.recompute import recompute_cagr_checks,recompute_pe_valuation_checks,_MICRON_EPS_SOURCE,_MICRON_EPS_URL,_MICRON_EPS_HASH
def fixture():
 # Synthetic cohort values, not actual private brokerage data.
 sources=[dict(id=_MICRON_EPS_SOURCE,url=_MICRON_EPS_URL,evidenceClass='official',notes=_MICRON_EPS_HASH),dict(id='micron-fy27q1-remarks',url='https://s25.q4cdn.com/621799436/files/doc_financials/2027/q1/Q1FY27-Prepared-Remarks.pdf',evidenceClass='official',notes='73dabf49c126aa2dccb37d1441842459bfb6eb35c16f2aba2e898d3da7f0c32e')]
 actuals=[dict(period=f'{y}Q{q}',quarter=q,currency='USD',evidenceClass='official',epsCalculation=dict(accountingBasis='US GAAP consolidated',basis='diluted')) for y in range(2023,2027) for q in range(1,5)]+[dict(period=f'{y}FY',quarter=None,currency='USD',evidenceClass='official',epsCalculation=dict(accountingBasis='US GAAP consolidated',basis='diluted')) for y in range(2023,2027)]+[dict(period='2027Q1',quarter=1,currency='USD',evidenceClass='official',epsCalculation=dict(accountingBasis='US GAAP consolidated',basis='diluted'))]
 c=dict(fiscalYear=2027,periodScope='FY',currency='USD',accountingBasis='unclear',shareBasis='diluted',sampleCount=1,sampleDateFrom='2026-12-18',sampleDateTo='2026-12-18',median=None,descriptiveMedian=None,singleEstimate=100,min=100,max=100,strictComparable=False,interpretation='single_broker_reference')
 return dict(asOfDate='2026-12-25',company=dict(slug='mu',ticker='MU',market='NASDAQ',currency='USD'),actuals=actuals,sources=sources,forecasts=[],dashboard=dict(forecastScenario='public-disclosures-only',headlineForecastYears=[],cagrCards=[],usFiscalResearch=dict(scope='US-GAAP-fiscal-quarters',brokerCoverage=dict(taskSources=38,independentlyReviewed=38,validBrokerReports=5,directReports=5,latestFinancialRelease='2026-12-17'),cohorts=[c],sourceIds=[x['id'] for x in sources])))
class USForwardScopeTests(unittest.TestCase):
 def checks(self,p,avail=None):return recompute_cagr_checks(p,avail)+recompute_pe_valuation_checks(p,avail)
 def assertNoBypass(self,p):
  x=self.checks(p);self.assertFalse(any(c['id'] in ('cagr.us_no_comparable_forecast.not_applicable','valuation.us_no_comparable_forecast.not_applicable') for c in x))
 def test_truthful_nonapplicable(self):
  x=self.checks(fixture());self.assertEqual([c['status'] for c in x],['PASS','PASS']);self.assertTrue(all(c['actual']=='not_applicable' for c in x))
 def test_missing_issuer_evidence_not_pass(self):
  x=self.checks(fixture(),{'micron-fy27q1-remarks'});self.assertEqual([c['status'] for c in x],['NOT_VERIFIED','NOT_VERIFIED'])
 def test_missing_reviews_no_bypass(self):
  p=fixture();p['dashboard']['usFiscalResearch']['brokerCoverage']['independentlyReviewed']=37;self.assertNoBypass(p)
 def test_unknown_receipt_source_no_bypass(self):
  p=fixture();p['dashboard']['usFiscalResearch']['sourceIds'][0]='unknown';self.assertNoBypass(p)
 def test_wrong_source_hash_no_bypass(self):
  p=fixture();p['sources'][0]['notes']='wrong';self.assertNoBypass(p)
 def test_strict_cohort_hidden_no_bypass(self):
  p=fixture();p['dashboard']['usFiscalResearch']['cohorts'][0]['accountingBasis']='GAAP';self.assertNoBypass(p)
 def test_false_consensus_no_bypass(self):
  p=fixture();p['dashboard']['usFiscalResearch']['cohorts'][0]['median']=100;self.assertNoBypass(p)
 def test_numeric_valuation_claim_no_bypass(self):
  p=fixture();p['dashboard']['valuation']={'eps':100,'pe':5,'targetPrice':500};self.assertNoBypass(p)
 def test_numeric_forecast_claim_no_bypass(self):
  p=fixture();p['forecasts']=[{'fiscalYear':2027,'eps':100}];self.assertNoBypass(p)
 def test_historical_or_future_cohort_date_no_bypass(self):
  for dt in ('2026-12-16','2026-12-26'):
   p=fixture();p['dashboard']['usFiscalResearch']['cohorts'][0]['sampleDateFrom']=dt;self.assertNoBypass(p)
 def test_other_market_and_preview_no_bypass(self):
  p=fixture();p['company']['ticker']='OTHER';self.assertNoBypass(p)
  p=fixture();p['dashboard']['micronPrivatePreview']={};self.assertNoBypass(p)
if __name__=='__main__':unittest.main()
