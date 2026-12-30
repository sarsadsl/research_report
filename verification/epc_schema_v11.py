"""Staged deterministic v1.1 gates. No actor, signing, production, or mutation."""
import json, math, pathlib, datetime,re
from jsonschema import Draft202012Validator, FormatChecker
ROOT=pathlib.Path(__file__).resolve().parent.parent/'research_system'/'schemas'
SCHEMA=json.loads((ROOT/'research-package-v1.1.schema.json').read_bytes())
V1=json.loads((ROOT/'research-package-v1.schema.json').read_bytes())
REGISTRY=json.loads((ROOT/'industry-metric-registry.json').read_bytes())
def validate_package(package):
 version=package.get('schemaVersion')
 schema=V1 if version=='1.0.0' else SCHEMA if version=='1.1.0' else None
 if schema is None:return ['UNKNOWN_SCHEMA_VERSION']
 errors=[f"SCHEMA:{'/'.join(map(str,e.path))}:{e.validator}" for e in Draft202012Validator(schema,format_checker=FormatChecker()).iter_errors(package)]
 if errors or version=='1.0.0':return errors
 def fail(ok,code):
  if not ok:errors.append(code)
 src={x['id']:x for x in package['sources']}; claims={x['id']:x for x in package['claims']}; sections={x['id'] for x in package['sections']}
 fail(len(src)==len(package['sources']),'DUPLICATE_SOURCE_ID');fail(len(claims)==len(package['claims']),'DUPLICATE_CLAIM_ID')
 asof=datetime.date.fromisoformat(package['asOfDate'])
 money=lambda x:x.startswith('money')
 profiles={(x['profileId'],x['scope']) for x in package['industryProfiles']}
 fail(len(profiles)==len(package['industryProfiles']),'DUPLICATE_PROFILE_SCOPE')
 primary=sum(x['role']=='primary' for x in package['industryProfiles']);fail(primary==1,'EXACTLY_ONE_PRIMARY')
 ids=set()
 def refs(item,official=False):
  si=item.get('sourceIds',[]);ci=item.get('claimIds',[])
  fail(all(x in src for x in si),'UNKNOWN_SOURCE_REFERENCE')
  fail(all(x in claims for x in ci),'UNKNOWN_CLAIM_REFERENCE')
  linked=set(y for x in ci if x in claims for y in claims[x]['sourceIds'])
  fail(not ci or set(si).issubset(linked),'CLAIM_SOURCE_LINK_MISMATCH')
  if official:fail(bool(si) and all(src.get(x,{}).get('evidenceClass')=='official' for x in si),'OFFICIAL_EVIDENCE_REQUIRED')
 def period(p,actual=False):
  start=datetime.date.fromisoformat(p['startDate']);end=datetime.date.fromisoformat(p['endDate'])
  fail(start<=end,'PERIOD_ORDER')
  if actual:fail(end<=asof,'ACTUAL_AFTER_AS_OF')
  fail((p['kind']=='quarter')==(p['fiscalQuarter'] is not None),'QUARTER_BASIS')
  fail(p['kind']!='point_in_time' or start==end,'POINT_IN_TIME_RANGE')
 def public_walk(v):
  if isinstance(v,dict):
   for k,x in v.items():
    fail(k not in {'privateOriginalPath','brokerName','brokerInstitution','rawPdf','rawResponse','reviewTrace','privateSourceIds','oauthToken','secret','reviewerPrompt','evidencePath'},'PRIVATE_FIELD_FORBIDDEN')
    public_walk(x)
  elif isinstance(v,list):
   for x in v:public_walk(x)
  elif isinstance(v,str):
   fail(not re.search(r'(?i)(?:(?<![A-Za-z0-9])[A-Z]:[\\/]|file://|drive\.google\.com|/private/|BEGIN (?:RSA |EC )?PRIVATE KEY)',v),'PRIVATE_PATH_OR_CREDENTIAL')
 public_walk(package)
 source_kind={x['sourceId']:x['kind'] for x in package['sourcePrivacy']}
 fail(len(source_kind)==len(package['sourcePrivacy']) and set(source_kind)==set(src),'SOURCE_PRIVACY_COVERAGE')
 broker_labels={'券商報告','券商預估','外資研究機構','本土研究機構','外資共識','內資共識','投行共識','市場共識'}
 for sid,row in src.items():
  kind=source_kind.get(sid)
  if kind=='public_official':fail(row['evidenceClass']=='official','SOURCE_CLASS_MISMATCH')
  elif kind=='broker_aggregate':
   fail(row['evidenceClass']=='market_consensus' and row['provider'] in broker_labels and row['title'] in broker_labels and not row.get('url') and not row.get('attachment'),'BROKER_PUBLIC_SOURCE_NOT_ANONYMOUS')
  elif kind=='public_third_party':fail(row['evidenceClass']=='third_party_fact' and bool(row.get('url','').startswith('https://')) and not row.get('attachment'),'THIRD_PARTY_NOT_PUBLIC')
  elif kind=='research_derivative':fail(row['evidenceClass']=='research_inference' and not row.get('attachment'),'DERIVATIVE_SOURCE_CLASS')
 for p in package['industryProfiles']:refs(p)
 for m in package['industryMetrics']:
  fail(m['id'] not in ids,'DUPLICATE_METRIC_ID');ids.add(m['id'])
  fail((m['profileId'],m['scope']) in profiles,'UNSELECTED_PROFILE_SCOPE')
  refs(m,m['evidenceStatus']=='official_actual');period(m['period'],m['evidenceStatus']!='sourced_estimate')
  fail((m['currency'] is not None)==money(m['unit']),'METRIC_CURRENCY_UNIT')
  if m['unit']=='percent' and m['basis']=='ratio_same_scope':
   fail(0<=m['value']<=100,'PERCENT_OUT_OF_RANGE')
   if m['evidenceStatus']=='derived':
    n,d=m['numerator'],m['denominator'];fail(n is not None and d is not None and d>0 and abs(m['value']-100*n/d)<=max(0.01,abs(m['value'])*.01),'RATIO_RECOMPUTE')
 for g in package['segmentGroups']:
  refs(g);period(g['period'],True)
  for row in g['rows']:refs(row)
  fail(len({x['label'] for x in g['rows']})==len(g['rows']),'DUPLICATE_SEGMENT_LABEL')
  if g['officialTotal'] is None:fail(g['reconciliationStatus']=='not_additive' and g['residual'] is None,'NO_TOTAL_NOT_ADDITIVE')
  else:
   total=g['officialTotal'];residual=total-sum(x['value'] for x in g['rows'])
   fail(g['residual'] is not None and abs(g['residual']-residual)<=1e-8,'SEGMENT_RESIDUAL_MISMATCH')
   if g['reconciliationStatus']=='exact':fail(abs(residual)<=1e-8,'SEGMENT_NOT_EXACT')
   if g['reconciliationStatus']=='within_tolerance':fail(total!=0 and abs(residual)<=abs(total)*.01,'SEGMENT_TOLERANCE')
   if g['reconciliationStatus']=='unreconciled':fail(abs(residual)>abs(total)*.01,'SEGMENT_UNRECONCILED_MISLABEL')
  fail(g['metric']!='reported_segment_profit' or g['basis']=='reported_segment_basis','SEGMENT_PROFIT_BASIS')
  fail(g['dimension']!='geography_customer_location' or g['basis']=='customer_location','GEOGRAPHY_BASIS')
  fail(g['dimension']!='geography_asset_location' or g['basis']=='asset_location','GEOGRAPHY_BASIS')
 cohort={x['id']:x for x in package['estimateCohorts']};fail(len(cohort)==len(package['estimateCohorts']),'DUPLICATE_COHORT_ID')
 for e in cohort.values():
  refs(e,e['publicationLabel']=='official_guidance');period(e['period']);start=datetime.date.fromisoformat(e['vintageStart']);end=datetime.date.fromisoformat(e['vintageEnd'])
  if e['publicationLabel'] in ('single_broker_reference','broker_estimate_aggregate'):
   fail(bool(e['sourceIds']) and all(source_kind.get(x)=='broker_aggregate' for x in e['sourceIds']),'BROKER_FORECAST_SOURCE_CLASS')
  if e['publicationLabel']=='research_inference':fail(any(source_kind.get(x)=='research_derivative' for x in e['sourceIds']),'INFERENCE_SOURCE_CLASS')
  fail(start<=end<=asof and e['stalenessDays']==(asof-end).days,'ESTIMATE_VINTAGE')
  fail(e['institutionCount']<=e['sampleCount'],'COHORT_INSTITUTION_COUNT')
  if e['aggregation']=='single_reference':fail(e['sampleCount']==1 and e['publicationLabel']!='broker_estimate_aggregate','SINGLE_REFERENCE_NOT_CONSENSUS')
  if e['publicationLabel']=='broker_estimate_aggregate':fail(e['sampleCount']>=2 and e['institutionCount']>=2 and e['basis']!='unspecified','INCOMPARABLE_AGGREGATE')
  if e['low'] is not None and e['high'] is not None:fail(e['low']<=e['high'] and (e['base'] is None or e['low']<=e['base']<=e['high']),'ESTIMATE_RANGE')
  if e['metric']=='eps':fail(e['unit']=='money_per_share' and e['scale']=='unit','EPS_UNIT_BASIS')
 prices={x['id']:x for x in package['priceSnapshots']};fail(len(prices)==len(package['priceSnapshots']),'DUPLICATE_PRICE_ID')
 for p in prices.values():
  refs(p);fail(all(source_kind.get(x) in ('public_official','public_third_party') for x in p['sourceIds']),'PRICE_PUBLIC_SOURCE')
  fail(datetime.date.fromisoformat(p['tradeDate'])<=asof and datetime.datetime.fromisoformat(p['asOfTimestamp'].replace('Z','+00:00')).date()>=datetime.date.fromisoformat(p['tradeDate']),'PRICE_DATE')
 for v in package['valuationReferences']:
  refs(v);c=cohort.get(v['epsCohortId']);p=prices.get(v['priceSnapshotId'])
  fail(c is not None and p is not None,'VALUATION_MISSING_LINK')
  if c and p:
   fail(c['metric']=='eps' and c['unit']=='money_per_share' and c['basis']!='unspecified' and c['currency']==p['currency'] and c['base'] is not None and c['base']>0 and abs(c['base']-v['eps'])<1e-8,'VALUATION_EPS_BASIS')
   fail(abs(v['pe']-p['price']/v['eps'])<=max(.01,abs(v['pe'])*.01),'PE_RECOMPUTE')
 for c in package['reportCoverage']:
  refs(c,True)
  if c['status']=='complete':fail(c['firstPeriod'] and c['latestOfficialPeriod'] and not c['missingPeriods'],'COVERAGE_INCOMPLETE')
  if c['latestOfficialPeriod']:fail(datetime.date.fromisoformat(c['latestOfficialPeriod'])<=asof,'COVERAGE_FUTURE')
  if c['status']=='not_applicable':fail(not c['missingPeriods'],'NOT_APPLICABLE_MISSING')
  if c['frequency']=='monthly':
   rows={(x['year'],x['month']) for x in package['monthlyRevenue']}
   if c['status']=='not_applicable':fail(not rows,'INAPPLICABLE_MONTHLY_VALUES')
   if c['firstPeriod'] and c['latestOfficialPeriod']:
    st=datetime.date.fromisoformat(c['firstPeriod']);en=datetime.date.fromisoformat(c['latestOfficialPeriod'])
    expected={(i//12,i%12+1) for i in range(st.year*12+st.month-1,en.year*12+en.month)}
    missing={(datetime.date.fromisoformat(x).year,datetime.date.fromisoformat(x).month) for x in c['missingPeriods']}
    fail(expected-rows==missing,'MONTHLY_COVERAGE_MISSING_MISMATCH')
 for g in package['sectionEligibility']:
  fail(g['sectionId'] in sections,'SECTION_UNKNOWN');refs(g)
  if g['status']=='eligible':fail(bool(g['sourceIds']),'SECTION_WITHOUT_SOURCE')
 for f in package['publicFindings']:
  refs(f);fail(f['sectionId'] in sections,'DISCLOSURE_SECTION_UNKNOWN')
 if 'epcContractRealization' in package:
  from .epc_contract_validation import validate_epc
  fail(any(x['profileId']=='cleanroom_epc' for x in package['industryProfiles']),'EPC_PROFILE_REQUIRED')
  errors.extend(validate_epc(package['epcContractRealization'],package['sources'],package['asOfDate']))
 b=package['brokerCoveragePublic'];fail(b['distinctInstitutions']<=b['validReports'] and b['directCompanyReports']<=b['validReports'],'BROKER_COUNT_INCONSISTENT')
 fail(b['countedAsResearchFloor']==(b['validReports']>=5),'BROKER_FLOOR')
 return errors

def validate_private_qa(qa, package, expected_package_hash):
    schema=json.loads((ROOT/'private-qa-v1.1.schema.json').read_bytes())
    errors=['PRIVATE_QA_SCHEMA:'+e.validator for e in Draft202012Validator(schema).iter_errors(qa)]
    if errors:return errors
    def fail(ok,code):
        if not ok:errors.append(code)
    fail(qa['packageHash']==expected_package_hash,'QA_PACKAGE_BINDING')
    if qa['status']!='blocked':
        fail(bool(qa['receiptHashes']) and len(set(qa['receiptHashes']))==len(qa['receiptHashes']),'QA_GENUINE_RECEIPTS_REQUIRED')
        fail(bool(qa['sources']) and all(x['verificationStatus']!='blocked' for x in qa['sources']),'QA_SOURCE_BLOCKED')
        public={x['id']:x for x in package.get('publicFindings',[])}
        for f in qa['findings']:
            if f['severity'] in ('P0','P1'):fail(f['disposition'] in ('corrected','verified'),'QA_HARD_FINDING')
            elif f['severity']=='P2':
                if f['disposition']=='disclosed_optional':fail(qa['status']=='pass_with_p2' and f['publicDisclosureId'] in public,'QA_P2_DISCLOSURE_REQUIRED')
                else:fail(f['disposition'] in ('corrected','verified'),'QA_UNRESOLVED_P2')
    return errors
