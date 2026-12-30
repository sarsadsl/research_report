"""EPC deterministic, source-bound arithmetic validation. Never certifies original PDF content or formal model review."""
from pathlib import Path
import json,datetime,calendar,math
from jsonschema import Draft202012Validator,FormatChecker
ROOT=Path(__file__).resolve().parent.parent/'research_system'/'schemas'
SCHEMA=json.loads((ROOT/'epc-contract-realization.schema.json').read_bytes())
BAL={
'contractLiabilityCurrent':'contract_liability_current','contractLiabilityNoncurrent':'contract_liability_noncurrent','contractLiabilityTotal':'contract_liability_total','contractAssetCurrent':'contract_asset_current','contractAssetNoncurrent':'contract_asset_noncurrent','contractAssetTotal':'contract_asset_total','tradeReceivablesNet':'trade_receivables_net','notesReceivableNet':'notes_receivable_net','relatedTradeReceivablesNet':'related_trade_receivables_net'}
FLOW={'recognizedRevenue':'reported_revenue','operatingCashFlowNet':'net_operating_cash_flow','customerCashReceipts':'direct_customer_cash_receipts'}
def validate_epc(module,sources,asof):
 e=[f'EPC_SCHEMA:{"/".join(map(str,x.path))}:{x.validator}' for x in Draft202012Validator(SCHEMA,format_checker=FormatChecker()).iter_errors(module)]
 if e:return e
 src={x['id']:x for x in sources}; asof=datetime.date.fromisoformat(asof)
 D=datetime.date.fromisoformat
 def fail(ok,code):
  if not ok:e.append(code)
 def pct(n,d):return (n/d)*100
 def prior_month_end(d,months):
  k=d.year*12+d.month-1-months;y,m=divmod(k,12);m+=1
  return datetime.date(y,m,calendar.monthrange(y,m)[1])
 def dates(p,tag):
  st,en,fy=map(D,[p['startDate'],p['endDate'],p['fiscalYearStart']]);fail(st<=en<=asof and fy<=st,tag+':PERIOD_ORDER')
  fail(fy.year==p['fiscalYear'],tag+':FISCAL_YEAR')
  q=p['quarter']; months=(en.year-fy.year)*12+en.month-fy.month+1
  fail(fy.day==1 and en.day==calendar.monthrange(en.year,en.month)[1],tag+':PERIOD_BOUNDARY')
  if p['kind']=='quarter':
   fail(q is not None and months==q*3 and st.day==1 and (en.year-st.year)*12+en.month-st.month==2,tag+':QUARTER_NOT_YTD')
  elif p['kind']=='annual':
   fail(q is None and st==fy and months==12,tag+':ANNUAL_PERIOD')
  else:fail(q is None and st==fy and months in (3,6,9,12),tag+':YTD_NOT_QUARTER')
  return st,en
 def measure(m,basis,scope,st,en,tag,explicit=None,negative=False):
  fail(m['basis']==basis,tag+':BASIS_MISMATCH');fail(m['scopeId']==scope,tag+':SCOPE_MISMATCH');fail(D(m['startDate'])==st and D(m['endDate'])==en,tag+':DATE_SCOPE_MISMATCH')
  v=m['value'];status=m['status'];origin=m['origin'];refs=m['sourceRefs']
  fail(status in ('reported','derived') if v is not None else status in ('not_disclosed','not_verified','not_applicable'),tag+':NULL_STATUS_MISMATCH')
  if v is not None:
   fail(isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v) and (negative or v>=0),tag+':INVALID_AMOUNT')
   fail(bool(refs),tag+':SOURCE_REQUIRED')
   fail(origin==(explicit or 'direct_disclosure') if status=='reported' else origin=='arithmetic',tag+':SOURCE_ORIGIN')
   if explicit:fail(status=='reported' and origin==explicit,tag+':COHORT_EXPLICIT_DISCLOSURE_REQUIRED')
   if status=='derived':fail(basis in ('contract_liability_total','contract_asset_total'),tag+':DERIVED_AMOUNT_NOT_ALLOWED_FOR_METRIC')
  else:fail(origin=={'not_disclosed':'examined_not_disclosed','not_verified':'not_verified','not_applicable':'not_applicable'}.get(status),tag+':MISSING_ORIGIN')
  if status=='not_disclosed':fail(bool(refs),tag+':EXAMINED_SOURCE_REQUIRED')
  for x in refs:
   s=src.get(x['sourceId'],{});fail(s.get('evidenceClass')=='official',tag+':OFFICIAL_SOURCE_REQUIRED')
   expected=s.get('rawSha256')
   if expected is not None:fail(expected==x['rawSha256'],tag+':RAW_SOURCE_HASH_MISMATCH')
   fail(bool(x['tableOrNote'].strip() and x['rowLabel'].strip() and x['periodColumn'].strip()),tag+':LOCATOR_REQUIRED')
  return v
 def calc(c,formula,value,reason,tag):
  fail(c['formula']==formula,tag+':FORMULA_MISMATCH')
  if value is None:fail(c['value'] is None and c['status']=='not_calculable' and c['missingReason']==reason,tag+':MISSING_AS_ZERO_OR_WRONG_REASON')
  else:fail(c['status']=='calculated' and c['missingReason'] is None and c['value'] is not None and abs(c['value']-value)<=0.00005,tag+':ARITHMETIC_MISMATCH')
 def division(n,d):
  if n is None:return None,'missing_numerator'
  if d is None:return None,'missing_denominator'
  if d==0:return None,'zero_denominator'
  if d<0:return None,'negative_denominator'
  return n/d,None
 def ratio(c,formula,n,d,tag,factor=100):
  v,r=division(n,d);calc(c,formula,None if v is None else v*factor,r,tag)
 def balance(b,scope,dt,tag,recs):
  fail(D(b['asOfDate'])==dt,tag+':SNAPSHOT_DATE')
  x={k:measure(b[k],v,scope,dt,dt,tag+'.'+k) for k,v in BAL.items()}
  for prefix in ['contractLiability','contractAsset']:
   a,d,t=(x[prefix+k] for k in ('Current','Noncurrent','Total'))
   if t is not None and b[prefix+'Total']['status']=='derived':
    fail(a is not None and d is not None and abs(t-a-d)<1e-8,tag+':DERIVED_TOTAL_REQUIRES_BOTH_COMPONENTS')
   if a is not None and d is not None and t is not None:
    diff=t-(a+d); candidates=[z for z in recs if z['snapshotDate']==dt.isoformat() and z['metric']==prefix+'Total']
    if diff!=0:
     fail(len(candidates)==1,tag+':TOTAL_COMPONENT_RECONCILIATION_REQUIRED')
     for z in candidates:
      q=abs(diff)/abs(t)*100 if t else None
      fail(z['reportedTotal']==t and z['componentSum']==a+d and z['difference']==diff and z['relativePct'] is not None and q is not None and abs(z['relativePct']-q)<0.00005,tag+':TOTAL_COMPONENT_RESIDUAL')
      fail(z['status']==('within_tolerance_disclosed' if q is not None and q<=1 else 'unreconciled'),tag+':SAME_SCOPE_1_PERCENT_POLICY')
    elif candidates:
     fail(all(z['status']=='exact' and z['difference']==0 and z['reportedTotal']==t and z['componentSum']==a+d for z in candidates),tag+':EXACT_RESIDUAL_MISMATCH')
  l,a=x['contractLiabilityTotal'],x['contractAssetTotal'];r='missing_numerator' if l is None else 'missing_denominator'
  calc(b['netContractLiability'],'closing_liability_minus_assets',None if l is None or a is None else l-a,r,tag+'.net')
  return x
 ids=set()
 for row in module['financialPeriods']:
  tag=row['id'];fail(tag not in ids,tag+':DUPLICATE_ROW');ids.add(tag)
  st,en=dates(row['period'],tag);opdt=st-datetime.timedelta(days=1);scope=row['scopeId'];recs=row['reconciliations']
  opening=balance(row['opening'],scope,opdt,tag+'.opening',recs);closing=balance(row['closing'],scope,en,tag+'.closing',recs)
  cmp={}
  for z in row['comparisons']:
   role=z['role'];fail(role not in cmp,tag+':DUPLICATE_COMPARISON');dt=prior_month_end(en,12 if role=='prior_year_same_date' else 3)
   cmp[role]=balance(z['balance'],scope,dt,tag+'.'+role,recs)
  f={k:measure(row['flows'][k],b,scope,st,en,tag+'.'+k,negative=k=='operatingCashFlowNet') for k,b in FLOW.items()}
  cohorts=row['recognitionCohorts'];fail(sum(x['scopeId']==scope for x in cohorts)==1,tag+':EXACTLY_ONE_PRIMARY_RECOGNITION_SCOPE')
  seen=set()
  for x in cohorts:
   t=tag+'.recognition.'+x['scopeId'];cs=x['scopeId'];fail(cs not in seen,t+':DUPLICATE_COHORT');seen.add(cs)
   p=x['recognitionPeriod'];fail(p==row['period'] and D(x['openingDate'])==opdt,t+':RECOGNITION_PERIOD_SCOPE')
   d=measure(x['openingContractLiability'],'opening_contract_liability',cs,opdt,opdt,t+'.opening')
   n=measure(x['recognizedRevenueFromOpening'],'opening_contract_liability_recognized_revenue',cs,st,en,t+'.recognized','explicit_opening_cohort_disclosure')
   if cs==scope:fail(d==opening['contractLiabilityTotal'],t+':OPENING_DENOMINATOR_NOT_OFFICIAL_BALANCE')
   if d is not None and n is not None:fail(n<=d,t+':RECOGNITION_EXCEEDS_OPENING')
   ratio(x['realizationRatePct'],'opening_cohort_recognized_div_opening',n,d,t+'.rate')
  l=closing['contractLiabilityTotal'];o=opening['contractLiabilityTotal'];derived=row['derived']
  ratio(derived['liabilityChangePct'],'closing_minus_opening_div_opening',None if l is None or o is None else l-o,o,tag+'.change')
  for key,role,formula,missing in [('liabilityYoYPct','prior_year_same_date','closing_minus_prior_year_div_prior_year','missing_prior_year'),('liabilityQoQPct','prior_quarter_end','closing_minus_prior_quarter_div_prior_quarter','missing_prior_quarter')]:
   if role not in cmp:calc(derived[key],formula,None,missing,tag+'.'+key)
   else:
    p=cmp[role]['contractLiabilityTotal'];ratio(derived[key],formula,None if l is None or p is None else l-p,p,tag+'.'+key)
  ratio(derived['ocfToRevenuePct'],'ocf_div_revenue',f['operatingCashFlowNet'],f['recognizedRevenue'],tag+'.ocf')
  a1=opening['tradeReceivablesNet'];a2=closing['tradeReceivablesNet'];ratio(derived['receivablesTurnoverTimes'],'revenue_div_average_trade_receivables',f['recognizedRevenue'],None if a1 is None or a2 is None else (a1+a2)/2,tag+'.turnover',1)
 for row in module['pipelinePeriods']:
  t=row['id'];fail(t not in ids,t+':DUPLICATE_ROW');ids.add(t);st,en=dates(row['period'],t);op=st-datetime.timedelta(days=1);scope=row['scopeId']
  d=measure(row['openingIssuerBacklog'],'issuer_backlog',scope,op,op,t+'.openingBacklog')
  measure(row['closingIssuerBacklog'],'issuer_backlog',scope,en,en,t+'.closingBacklog')
  measure(row['newSignedOrders'],'new_signed_orders',scope,st,en,t+'.newOrders')
  x=row['openingBacklogCohort'];fail(x['scopeId']==scope and x['recognitionPeriod']==row['period'] and D(x['openingDate'])==op,t+':BACKLOG_COHORT_SCOPE')
  b=measure(x['openingBacklog'],'opening_issuer_backlog',scope,op,op,t+'.openingCohort')
  fail(b==d,t+':BACKLOG_DENOMINATOR_NOT_OFFICIAL_OPENING_STOCK')
  n=measure(x['recognizedRevenueFromOpeningBacklog'],'opening_backlog_recognized_revenue',scope,st,en,t+'.recognizedBacklog','explicit_backlog_cohort_disclosure')
  if n is not None and d is not None:fail(n<=d,t+':BACKLOG_RECOGNITION_EXCEEDS_OPENING')
  ratio(x['backlogRealizationRatePct'],'opening_backlog_recognized_div_opening_backlog',n,b,t+'.backlogRate')
  rpo=measure(row['remainingPerformanceObligations'],'ifrs15_remaining_performance_obligations',scope,en,en,t+'.rpo')
  schedule=row['expectedRevenueSchedule'];status=row['scheduleStatus'];fail((bool(schedule) and status in ('reported','partial')) or (not schedule and status in ('not_disclosed','not_verified','not_applicable')),t+':SCHEDULE_NULL_STATUS')
  vals=[];years=set()
  for z in schedule:
   y=z['expectedRevenueYear'];fail(y>=en.year and y not in years and D(z['asOfDate'])==en,t+':SCHEDULE_YEAR_OR_DATE');years.add(y)
   v=measure(z['amount'],'ifrs15_rpo_expected_revenue_year',scope,en,en,t+'.rpoSchedule');vals.append(v)
  if status in ('reported','partial'):
   fail(rpo is not None and all(v is not None for v in vals),t+':RPO_SCHEDULE_REQUIRES_OFFICIAL_TOTAL')
   if rpo is not None and all(v is not None for v in vals):
    fail(sum(vals)<=rpo and (status!='reported' or abs(sum(vals)-rpo)<1e-8),t+':RPO_SCHEDULE_RECONCILIATION')
 return e
