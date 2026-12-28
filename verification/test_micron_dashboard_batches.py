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

 def test_exact_q4_redundant_corroboration_only(self):
  import copy
  p,e,f=self.fixture()
  method='Primary additive Q4 GAAP flows = fiscal-year 10-K amounts less the Q3 10-Q reported nine-month amounts; independently corroborated by the sum of Q1, Q2 and Q3 standalone 10-Q quarter flows. The Q4 issuer deck directly reports GAAP diluted EPS and weighted-average diluted shares.'
  p['claims']=[]
  for y in (2023,2024,2025):
   row=next(x for x in p['actuals'] if x['period']==f'{y}Q4');yy=str(y)[2:]
   ids=row['sourceIds']+[f'micron-fy{yy}q1-filing',f'micron-fy{yy}q2-filing']
   claim=f'mu-{y}q4-issuer';row['sourceIds']=ids;row['claimIds']=[claim]
   p['claims'].append(dict(id=claim,evidenceClass='official',sourceIds=ids,method=method))
  result=f(p,e);self.assertEqual(len(result),20)
  for mutation in ('one_extra','unknown','unrelated','claim_scope','claim_method','raw_hash','actual_page'):
   a,b=copy.deepcopy(p),copy.deepcopy(e)
   row=next(x for x in a['actuals'] if x['period']=='2025Q4')
   claim=next(x for x in a['claims'] if x['id']=='mu-2025q4-issuer')
   if mutation=='one_extra':row['sourceIds'].pop();claim['sourceIds']=row['sourceIds']
   if mutation=='unknown':row['sourceIds'].append('micron-fy26q2-filing');claim['sourceIds']=row['sourceIds']
   if mutation=='unrelated':next(x for x in a['actuals'] if x['period']=='2025Q2')['sourceIds'].append('micron-fy25q1-filing')
   if mutation=='claim_scope':claim['sourceIds']=[]
   if mutation=='claim_method':claim['method']='unsupported'
   if mutation=='raw_hash':next(x for x in b if x['id']=='micron-fy25q1-filing')['fileSha256']='0'*64
   if mutation=='actual_page':next(x for x in a['actuals'] if x['period']=='2025Q1')['epsCalculation']['numerator']['location']='PDF p99, fake'
   with self.assertRaises(GeminiReviewError,msg=mutation):f(a,b)

 def test_q4_compaction_only_exact_claim_slot_and_verified_literal_ranges(self):
  import copy,hashlib
  from verification.micron_review_context import compact_micron_q4_claim_group
  h=lambda x:hashlib.sha256(x.encode()).hexdigest()
  method='Primary additive Q4 GAAP flows = fiscal-year 10-K amounts less the Q3 10-Q reported nine-month amounts; independently corroborated by the sum of Q1, Q2 and Q3 standalone 10-Q quarter flows. The Q4 issuer deck directly reports GAAP diluted EPS and weighted-average diluted shares.'
  ids=['mu-2024q4-issuer','mu-2025q1-issuer','mu-2025q2-issuer','mu-2025q3-issuer','mu-2025q4-issuer']
  raw='[Page 5]\nExact period\nOriginal row A\nOmitted line\nOriginal row B\n'
  ranges=[[0,raw.index('Omitted')],[raw.index('Original row B'),len(raw)]]
  compact=''.join(raw[a:b] for a,b in ranges)
  pin={'fileSha256':'a'*64,'citedExcerptSha256':h(raw),'ranges':ranges,'compactSha256':h(compact)}
  source={'id':'component-source','fileSha256':'a'*64,'citedExcerptSha256':h(raw),'excerpt':raw}
  direct={'id':'direct-source','excerpt':'full evidence unchanged'}
  unit={'scope':{'collections':['claims']},'packageSlice':{'claims':[{'id':i,'method':method if i.endswith('q4-issuer') else 'direct','sourceIds':['component-source'] if i.endswith('q4-issuer') else ['direct-source']} for i in ids]},'reportSections':[],'sourceEvidence':[source,direct]}
  with patch('verification.micron_review_context._Q4_CORROBORATION_COMPACT_PINS',{'component-source':pin}):
   result=compact_micron_q4_claim_group(unit)
   self.assertEqual(result['sourceEvidence'][0]['excerpt'],compact)
   self.assertEqual(result['sourceEvidence'][0]['originalCitedExcerptSha256'],h(raw))
   self.assertEqual(result['sourceEvidence'][1],direct)
   self.assertEqual(unit['sourceEvidence'][0]['excerpt'],raw)
   bad=copy.deepcopy(unit);bad['packageSlice']['claims'].pop()
   self.assertIsNone(compact_micron_q4_claim_group(bad))
   bad=copy.deepcopy(unit);bad['sourceEvidence'][0]['fileSha256']='b'*64
   with self.assertRaises(GeminiReviewError):compact_micron_q4_claim_group(bad)
   bad=copy.deepcopy(unit);bad['sourceEvidence'][0]['excerpt']+='tamper'
   with self.assertRaises(GeminiReviewError):compact_micron_q4_claim_group(bad)
   bad=copy.deepcopy(unit);bad['packageSlice']['claims'][1]['sourceIds'].append('component-source')
   with self.assertRaises(GeminiReviewError):compact_micron_q4_claim_group(bad)