"""Versioned responsive EPC reader review context. No model or signing authority.
Authenticated controller must pin the exact reader profile and HTML. Ordinary V1
and old page-layout EPC contexts must not pass through this adapter.
"""
from __future__ import annotations
from decimal import Decimal, ROUND_HALF_UP
from html.parser import HTMLParser
import json,re
from .hashing import sha256_canonical,sha256_bytes
from .epc_review_plan import require
PROFILE="epc-reader-v1"
HASH=re.compile(r"^[a-f0-9]{64}$")

def _payload(text):
    m=re.search(r'<script\b[^>]*id=["\']research-report-payload["\'][^>]*>([\s\S]*?)</script>',text)
    return json.loads(m.group(1)) if m else None

def is_reader_html(text):
    p=_payload(text)
    return isinstance(p,dict) and p.get("profileName")==PROFILE

class _ReaderDom(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.sections=[];self.sources=[];self.claims=[];self.matrix=[];self.chart_ids=[];self.nav=[];self.chapter=None;self.heading=False;self.claim=None;self.claim_text=False;self.source=None;self.in_appendix=False
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=="section" and "chapter" in a.get("class","").split():
            require(self.chapter is None,"EPC_READER_NESTED_SECTION");self.chapter={"id":a.get("id"),"title":"","text":[],"charts":[]};self.sections.append(self.chapter)
        if self.chapter is not None and tag=="h2":self.heading=True
        if tag=="figure" and "data-quant-chart" in a:
            require(self.chapter is not None,"EPC_READER_CHART_OUTSIDE_SECTION");self.chapter["charts"].append(a.get("id"));self.chart_ids.append(a.get("id"))
        if tag=="article" and "data-public-source-id" in a:self.source={"id":a["data-public-source-id"],"url":None};self.sources.append(self.source)
        if self.source is not None and tag=="a" and self.source["url"] is None:self.source["url"]=a.get("href")
        if tag=="article" and "data-claim-id" in a:self.claim={"id":a["data-claim-id"],"text":""};self.claims.append(self.claim)
        if self.claim is not None and tag=="p":self.claim_text=True
        if "matrix-cell" in a.get("class","").split():self.matrix.append(a.get("data-value"))
        if tag=="a" and a.get("href","").startswith("#s") and self.chapter is None:self.nav.append(a["href"][1:])
    def handle_endtag(self,tag):
        if tag=="h2":self.heading=False
        if tag=="p":self.claim_text=False
        if tag=="article":self.claim=None;self.source=None
        if tag=="section":self.chapter=None
    def handle_data(self,data):
        if self.chapter is not None:
            self.chapter["text"].append(data)
            if self.heading:self.chapter["title"]+=data
        if self.claim is not None and self.claim_text:self.claim["text"]+=data

ORDER=('revenue','margin','eps','cash','contracts','orders','concentration')
LABEL={'green':'綠燈｜正向','yellow':'黃燈｜留意','red':'紅燈｜警訊','gray':'灰燈｜資料不足'}
TITLES={'revenue':'營收動能','margin':'本業獲利率','eps':'EPS 兌現','cash':'營業現金流','contracts':'合約資產與負債','orders':'訂單能見度','concentration':'客戶集中風險'}
Q=re.compile(r'^\d{4}Q[1-4]$')
NUM=re.compile(r'(?<![\d])[-+]?\d[\d,]*\.\d{2}(?!\d)')
def d(x):
    if type(x) not in (int,float):return None
    y=Decimal(str(x));return y if y.is_finite() else None
def pct(a,b):
    return (a/b-1)*100 if a is not None and b is not None and b>0 else None
def delta(a,b):
    return a-b if a is not None and b is not None else None
def directional(a,b,level=None):
    if level is not None and level<0:return 'red'
    if a is None or b is None:return 'gray'
    if a>=0 and b>=0 and (a>0 or b>0):return 'green'
    if a<0 and b<0:return 'red'
    return 'yellow'
def money(r,v):
    x=d(v)
    if x is None:return None
    scales={'unit':1,'thousand':1000,'million':1000000,'billion':1000000000}
    require(r.get('currency')=='TWD' and r.get('scale') in scales,'EPC_SIGNAL_MONEY_BASIS')
    return x*scales[r['scale']]/100000000
def refs(rows):
    return {sid for x in rows if x for sid in x.get('sourceIds',[])}
def sr(*rows):
    return {r['sourceId'] for x in rows if x for r in x.get('sourceRefs',[])}
def expected(pkg):
    q=sorted((a for a in pkg['actuals'] if Q.fullmatch(a['period'])),key=lambda a:a['period']);m=sorted(pkg['monthlyRevenue'],key=lambda x:(x['year'],x['month']))
    last=q[-1];market=m[-1];f=max(pkg['epcContractRealization']['financialPeriods'],key=lambda r:r['period']['endDate'])
    prev=next((x for x in q if x['period']==(f"{last['fiscalYear']-1}Q4" if last['quarter']==1 else f"{last['fiscalYear']}Q{last['quarter']-1}")),None)
    yoy=next((x for x in q if x['period']==f"{last['fiscalYear']-1}Q{last['quarter']}"),None)
    r=[x for x in m if x['year']==market['year'] and x['month']<=market['month']];b=[x for x in m if x['year']==market['year']-1 and x['month']<=market['month']]
    def sum_months(xs):
        if len(xs)!=market['month'] or any(x['month']!=i+1 or money(x,x.get('revenue')) is None for i,x in enumerate(xs)):return None
        return sum(money(x,x['revenue']) for x in xs)
    cum=pct(sum_months(r),sum_months(b));mq=delta(d(last.get('operatingMargin')),d((prev or {}).get('operatingMargin')));my=delta(d(last.get('operatingMargin')),d((yoy or {}).get('operatingMargin')))
    eq=pct(d(last.get('eps')),d((prev or {}).get('eps')));ey=pct(d(last.get('eps')),d((yoy or {}).get('eps')))
    op=f['opening'];cl=f['closing'];flows=f['flows'];v=lambda x,k: money(f,(x.get(k) or {}).get('value'))
    ca,ca0=v(cl,'contractAssetTotal'),v(op,'contractAssetTotal');li,li0=v(cl,'contractLiabilityTotal'),v(op,'contractLiabilityTotal');ar,ar0=v(cl,'tradeReceivablesNet'),v(op,'tradeReceivablesNet')
    net=delta(li,ca);chg=pct(ca,ca0);ocf,rev=v(flows,'operatingCashFlowNet'),v(flows,'recognizedRevenue');cash_ratio=ocf/rev*100 if ocf is not None and rev is not None and rev>0 else None
    bs='gray' if None in (net,chg,ocf) else 'red' if net<0 and ocf<0 else 'green' if net>0 and chg<=0 and ocf>0 else 'yellow'
    backlog=sorted((x for x in pkg.get('industryMetrics',[]) if x['metricId']=='backlog' and d(x.get('value')) is not None),key=lambda x:x['period']['endDate'])
    bo=backlog[-1] if backlog else None;bp=backlog[-2] if len(backlog)>1 else None
    comparable=bo and bp and bo.get('scope') and bo.get('basis') and all(bo.get(k)==bp.get(k) for k in ('scope','basis','currency','scale','unit','evidenceStatus')) and bo['evidenceStatus']=='official_actual'
    bc=pct(d(bo['value']),d(bp['value'])) if comparable else None
    conc=max((x for x in pkg.get('industryMetrics',[]) if x['metricId']=='customer_concentration' and d(x.get('value')) is not None),key=lambda x:x['period']['endDate'],default=None);cv=d(conc['value']) if conc else None
    period=f"{f['period']['startDate']}–{f['period']['endDate']}"
    items={
      'revenue':(directional(d(market.get('yoy')),cum),[d(market.get('yoy')),d(market.get('mom')),cum],refs([market,*r,*b]),f"{market['year']}/{market['month']}"),
      'margin':(directional(mq,my,d(last.get('operatingMargin'))),[d(last.get('operatingMargin')),mq,my],refs([last,prev,yoy]),last['period']),
      'eps':(directional(eq,ey,d(last.get('eps'))),[d(last.get('eps')),eq,ey],refs([last,prev,yoy]),last['period']),
      'cash':('gray' if ocf is None else 'green' if ocf>0 else 'red' if ocf<0 else 'yellow',[ocf,cash_ratio],sr(flows.get('operatingCashFlowNet'),flows.get('recognizedRevenue')),period),
      'contracts':(bs,[li,pct(li,li0),ca,chg,net],sr(op.get('contractAssetTotal'),cl.get('contractAssetTotal'),op.get('contractLiabilityTotal'),cl.get('contractLiabilityTotal'),op.get('tradeReceivablesNet'),cl.get('tradeReceivablesNet'),flows.get('operatingCashFlowNet')),f['period']['endDate']),
      'orders':('gray' if bc is None else 'green' if bc>0 else 'yellow',[money(bo,bo['value']),bc] if bo else [],refs([bo,bp]),bo['period']['endDate'] if bo else '未揭露'),
      'concentration':('gray' if cv is None else 'red' if cv>=70 else 'yellow' if cv>=30 else 'green',[cv] if cv is not None else [],refs([conc]),conc['period']['endDate'] if conc else '未揭露')
    }
    counts={k:sum(items[x][0]==k for x in ORDER[:4]) for k in LABEL}
    overall='red' if counts['red']>=2 else 'green' if counts['green']==4 else 'gray' if counts['gray']==4 else 'yellow'
    focus=['margin','orders','contracts'] if items['orders'][0]!='gray' else ['margin','concentration','cash'] if items['concentration'][0]=='red' else ['contracts','cash','revenue'] if items['contracts'][0]!='green' else ['margin','cash','orders']
    return items,counts,overall,focus,[ar,pct(ar,ar0)]
class Cards(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True);self.rows=[];self.card=None;self.value=False;self.part=None;self.watch=[];self.watch_depth=0
    def handle_starttag(self,tag,attrs):
        a=dict(attrs);classes=a.get('class','').split()
        if tag=='article' and 'signal-card' in classes:
            require(self.card is None,'EPC_SIGNAL_NESTED_CARD');self.card=[a.get('data-signal'),a.get('data-light'),'']
        if self.card is not None and tag=='p' and 'signal-value' in classes:self.value=True
        if tag=='ol' and 'watch-list' in classes:self.watch_depth=1
        if self.watch_depth and tag=='b':self.part=''
    def handle_data(self,text):
        if self.value:self.card[2]+=text
        if self.part is not None:self.part+=text
    def handle_endtag(self,tag):
        if tag=='p':self.value=False
        if tag=='article' and self.card is not None:self.rows.append(tuple(self.card));self.card=None
        if tag=='b' and self.part is not None:self.watch.append(self.part);self.part=None
        if tag=='ol':self.watch_depth=0
def numeric_match(text,expected_values):
    require(isinstance(text,str),'EPC_SIGNAL_NUMERIC_TEXT')
    got=[Decimal(x.replace(',','')) for x in NUM.findall(text)];vals=[x for x in expected_values if x is not None]
    require(len(got)==len(vals) and all(abs(a-b)<=Decimal('0.00501') for a,b in zip(got,vals)),'EPC_SIGNAL_VALUE_MISMATCH')
    if any(x is None for x in expected_values):require('未揭露' in text,'EPC_SIGNAL_MISSING_NOT_DISCLOSED')
def verify_fundamental_signals(pkg,payload,html):
    signal=payload.get('fundamentalSignals')
    require(type(signal) is dict and signal.get('ruleVersion')=='epc-observation-lights-v1','EPC_SIGNAL_MISSING_OR_VERSION')
    items,counts,overall,focus,receivables=expected(pkg)
    rows=signal.get('signals');require(type(rows) is list and [x.get('key') for x in rows]==list(ORDER),'EPC_SIGNAL_ROSTER')
    require(signal.get('counts')==counts and signal.get('overall')==overall and signal.get('label')==LABEL[overall] and signal.get('focus')==focus,'EPC_SIGNAL_SUMMARY')
    public={x['id'] for x in pkg['sources']}
    for x in rows:
        k=x['key'];status,values,sids,period=items[k]
        require(x.get('status')==status and x.get('label')==LABEL[status] and x.get('title')==TITLES[k] and x.get('period')==period and x.get('core') is (k in ORDER[:4]),'EPC_SIGNAL_LABEL_STATUS_PERIOD')
        require(len(x.get('sourceIds',[]))==len(sids) and set(x['sourceIds'])==sids and sids<=public,'EPC_SIGNAL_SOURCE_SCOPE')
        numeric_match(x['value'],values)
        if k=='contracts':numeric_match(x['reason'],receivables)
    require('逐月加總推算' in rows[0]['value'] and '非直接抄錄公司公告累計' in rows[0]['reason'],'EPC_SIGNAL_MONTHLY_BASIS')
    dom=Cards();dom.feed(html)
    require(dom.rows==[(x['key'],x['status'],x['value']) for x in rows] and dom.watch==[TITLES[k] for k in focus],'EPC_SIGNAL_VISIBLE_DOM')
    return {'status':'PASS','count':len(rows),'overall':overall,'focus':focus,'sourceCount':len(set().union(*(x[2] for x in items.values())))}


def bind_reader_report(package,raw,*,expected_reader_profile_hash,expected_report_hash):
    require(isinstance(raw,bytes) and HASH.fullmatch(expected_reader_profile_hash or "") and HASH.fullmatch(expected_report_hash or ""),"EPC_READER_EXPECTED_HASH_REQUIRED")
    require(sha256_bytes(raw)==expected_report_hash,"EPC_READER_REPORT_HASH_MISMATCH")
    text=raw.decode("utf-8");p=_payload(text)
    require(isinstance(p,dict) and p.get("profileName")==PROFILE and p.get("schemaVersion")=="1.1.0" and package.get("schemaVersion")=="1.1.0","EPC_READER_PROFILE_MISMATCH")
    require(p.get("packageHash")==sha256_canonical(package) and p.get("company",{}).get("slug")==package["company"]["slug"],"EPC_READER_PACKAGE_BINDING")
    require(p.get("profile",{}).get("profileHash")==expected_reader_profile_hash and p["profile"].get("expectedPages")==14 and p["profile"].get("viewportMode")=="responsive-logical-sections","EPC_READER_PROFILE_HASH_MISMATCH")
    require(p.get("report",{}).get("status")==package["report"]["status"] and p["report"].get("version")==package["report"]["version"],"EPC_READER_REPORT_IDENTITY")
    sources=[{"id":s["id"],"url":s["url"]} for s in package["sources"]];claims=[{"id":c["id"],"text":c["text"]} for c in package["claims"]]
    require(p.get("publicSourceIds")==[s["id"] for s in sources] and p.get("publicClaimIds")==[c["id"] for c in claims],"EPC_READER_ROSTER_MISMATCH")
    dom=_ReaderDom();dom.feed(text)
    if any(x.get("profileId")=="cleanroom_epc" and x.get("role")=="primary" for x in package.get("industryProfiles",[])):
        verify_fundamental_signals(package,p,text)
    require(dom.sources==sources and dom.claims==claims,"EPC_READER_DOM_ROSTER_MISMATCH")
    sens=package["dashboard"]["brokerEpsSensitivity"]
    matrix=[str((Decimal(str(a))*Decimal(str(b))).quantize(Decimal(".01"),rounding=ROUND_HALF_UP)) for a in sens["eps"] for b in sens["multiples"]]
    require(len(matrix)==9 and matrix==dom.matrix==[x["value"] for x in p["matrixCells"]],"EPC_READER_MATRIX_MISMATCH")
    sections=p.get("sections");charts=p.get("chartManifest");require(isinstance(sections,list) and len(sections)==14 and isinstance(charts,list),"EPC_READER_SECTION_SCOPE")
    require([s["id"] for s in sections]==[s["id"] for s in dom.sections]==dom.nav and dom.chart_ids==[c["id"] for c in charts],"EPC_READER_DOM_CHAPTER_OR_CHART_ORDER")
    sm={s["id"] for s in sources};cm={c["id"] for c in claims};ch={c["id"]:c for c in charts};out=[]
    for s,d in zip(sections,dom.sections):
        require(s["title"]==d["title"] and s["chartIds"]==d["charts"] and set(s["sourceIds"])<=sm and set(s["claimIds"])<=cm,"EPC_READER_SECTION_BINDING")
        vals=[ch[c] for c in s["chartIds"]];require(all(set(v["sourceIds"])<=sm for v in vals),"EPC_READER_CHART_SOURCE")
        # Actual DOM text: the appendix itself is huge, but individual exact
        # claims and sources remain present as their independently scoped package
        # units; appendix roster/order and every text/link already validated.
        rendered=" ".join("".join(d["text"]).split()) if s["id"]!="s14" else "完整官方來源/研究主張附錄：逐筆精確DOM核對；全原始來源及主張仍由 package units 送審。"
        out.append({"id":s["id"],"title":s["title"],"type":"financial-table" if "actuals" in s["fields"] else "analysis","payloadRefs":[k for k in s["fields"] if k in package],"sourceIds":s["sourceIds"],"claimIds":s["claimIds"],"readerCharts":vals,"renderedText":rendered})
    scope_hash=sha256_canonical({"readerProfileHash":expected_reader_profile_hash,"reportHash":expected_report_hash,"sections":out})
    return out,{"readerProfileHash":expected_reader_profile_hash,"readerScopeHash":scope_hash,"sections":out,"sha256":expected_report_hash,"file":f"public/research/reports/{package['company']['slug']}.html","charCount":len(text)}


def assert_reader_batch_coverage(sections,claims,specs):
    """Reconstruct all exact section objects and canonical claims from actual
    model payloads, not a claimed set of IDs. Full raw excerpt coverage remains
    an independent hard check in the batch splitter."""
    expected={x["id"]:x for x in sections}
    claim_expected={x["id"]:x for x in claims}
    found={};claim_found={}
    for spec in specs:
        for row in spec.context_payload.get("reportSections",[]):
            value={k:v for k,v in row.items() if k!="reviewScopeNote"}
            sid=value.get("id")
            require(sid in expected and value==expected[sid],"EPC_READER_BATCH_SECTION_CHANGED")
            found[sid]=value
        for row in spec.context_payload.get("packageSlice",{}).get("claims",[]):
            require(row.get("id") in claim_expected and row==claim_expected[row["id"]],"EPC_READER_BATCH_CLAIM_CHANGED")
            claim_found[row["id"]]=row
    require(found==expected and claim_found==claim_expected,"EPC_READER_BATCH_SCOPE_INCOMPLETE")
