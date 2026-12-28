import unittest
from unittest.mock import patch
from verification.test_gemini_review import _make_synthetic_context
from verification.gemini_review import split_review_context_into_batches,GeminiReviewError
class USDashboardBatchTests(unittest.TestCase):
 def test_nested_us_scope_and_full_source_excerpts(self):
  ctx=_make_synthetic_context();pkg=ctx['package']
  for company in (ctx['company'],pkg['company']):company.update(slug='mu',ticker='MU',market='NASDAQ')
  pkg['report']['slug']='mu'
  ids=[x['id'] for x in ctx['sourceEvidence']]
  dash=pkg['dashboard']
  dash['usFiscalResearch']={'scope':'US-GAAP-fiscal-quarters','brokerCoverage':{'synthetic':5},'cohorts':[{'syntheticEstimate':100}], 'sourceIds':ids,'issuerFacts':{'cashFlow':{'synthetic':11},'guidance':{'synthetic':22},'segments':[{'synthetic':33}]}}
  for i,e in enumerate(ctx['sourceEvidence']):e['excerpt']='\n'.join(f'SYNTHETIC SOURCE {i} LINE {n:04}: '+('abcdefgh' * 8) for n in range(300))
  with patch("verification.micron_review_context.prepare_micron_source_scope",side_effect=lambda pkg,src:src):
   specs=split_review_context_into_batches(ctx,max_prompt_chars=6000,couple_claims_to_sources=True)
  self.assertTrue(specs);self.assertTrue(all(len(x.prompt)<=6000 for x in specs))
  slices=[b.context_payload['packageSlice'].get('dashboard',{}) for b in specs]
  self.assertTrue(any(s.get('estimateNote')==dash['estimateNote'] for s in slices))
  u=[s['usFiscalResearch'] for s in slices if 'usFiscalResearch' in s]
  facts={}
  for q in u:facts.update(q.get('issuerFacts',{}))
  self.assertEqual(facts,dash['usFiscalResearch']['issuerFacts'])
  self.assertTrue(any(q.get('cohorts')==dash['usFiscalResearch']['cohorts'] for q in u))
  self.assertTrue(any(q.get('brokerCoverage')==dash['usFiscalResearch']['brokerCoverage'] for q in u))
  for source in ctx['sourceEvidence']:
   covered=set()
   for b in specs:
    for e in b.context_payload['sourceEvidence']:
     if e['id']!=source['id']:continue
     start,end=e.get('excerptRange',[0,len(source['excerpt'])]);self.assertEqual(e['excerpt'],source['excerpt'][start:end]);covered.update(range(start,end))
   self.assertEqual(len(covered),len(source['excerpt']))
 def test_non_us_guard_not_broadened(self):
  ctx=_make_synthetic_context();ctx['package']['dashboard']['sourceIds']=[x['id'] for x in ctx['sourceEvidence']]
  for e in ctx['sourceEvidence']:e['excerpt']='x'*20000
  with self.assertRaises(GeminiReviewError):split_review_context_into_batches(ctx,max_prompt_chars=6000,couple_claims_to_sources=True)

class USCitedPageScopeTests(unittest.TestCase):
 def fixture(self):
  # Public issuer/pin metadata with synthetic text only, not a formal source receipt.
  import json,hashlib
  from pathlib import Path
  from verification.test_micron_history_precision import HistoryPrecisionTests
  from verification.micron_review_context import prepare_micron_source_scope
  case=HistoryPrecisionTests();case.setUp();p=case.p
  root=Path(__file__).resolve().parents[1];spec=json.loads((root/'scripts/fixtures/micron-raw-history-pins.json').read_bytes())
  remark=json.loads((root/'scripts/fixtures/micron-public-fy27q1-details.json').read_bytes())['source']
  p['sources'].append(dict(id=remark['id'],url=remark['url'],publishedDate=remark['publishedDate'],notes=remark['sha256'],evidenceClass='official'))
  evidence=[]
  for src in p['sources']:
   sid=src['id']
   pin=spec['sources'].get(sid)
   if pin: digest=pin['sha256']
   elif sid==remark['id']:digest=remark['sha256']
   else:digest='1f811f2a246899eb6a9a7fc2d0f60391a08db22b806f681b33f73e516d43e52e'
   raw=''.join(f'[Page {n}]\nSYNTHETIC PAGE {n}\n' for n in range(1,90))
   evidence.append(dict(id=sid,evidenceClass='official',restricted=False,available=True,fileSha256=digest,textSha256=hashlib.sha256(raw.encode()).hexdigest(),excerpt=raw))
  return p,evidence,prepare_micron_source_scope
 def test_exact_pins_required_and_all_cited_sources(self):
  p,e,f=self.fixture();out=f(p,e);self.assertEqual(len(out),20)
  for source in out:
   if source.get('citedPdfPages'):self.assertTrue(source['excerpt'].startswith('[Page '))
   else:self.assertEqual(source['excerpt'],next(x['excerpt'] for x in e if x['id']==source['id']))
 def test_wrong_hash_missing_pages_and_location_rejected(self):
  import copy
  p,e,f=self.fixture()
  for mutation in ('hash','text','unknownSource','page'):
   a,b=copy.deepcopy(p),copy.deepcopy(e)
   if mutation=='hash':b[1]['fileSha256']='a'*64
   if mutation=='text':b[1]['excerpt']+='changed'
   if mutation=='unknownSource':b[1]['id']='unknown'
   if mutation=='page':
    r=next(x for x in a['actuals'] if x['period']=='2023Q1');r['epsCalculation']['numerator']['location']='PDF p99, fake'
   with self.assertRaises(GeminiReviewError):f(a,b)
