"""Generic, offline broker evidence rules; no source data or model invocation."""
from datetime import date
from decimal import Decimal,ROUND_HALF_UP,InvalidOperation
from statistics import median
from collections import defaultdict
from jsonschema import Draft202012Validator
import hashlib,re,calendar,copy,unicodedata,math
class DataError(ValueError):pass
def require(ok,code):
    if not ok:raise DataError(code)

def verify_quote(private_pages, citation):
    """Exact page-bound quote only. Presence alone is not numeric/basis proof."""
    require(set(citation)=={'documentSha256','page','quote'},'BROKER_CITATION_FIELDS')
    q=citation['quote']; p=citation['page']; h=citation['documentSha256']
    require(isinstance(q,str) and 4<=len(q)<=4000 and type(p) is int and h in private_pages and p in private_pages[h],'BROKER_CITATION_INVALID')
    # Preserve every character except whitespace, including PDF line-wrap.
    # This only proves contiguous quote presence, not column or accounting semantics.
    norm=lambda t: re.sub(r'\s+',' ',t).strip()
    require(norm(q) in norm(private_pages[h][p]),'BROKER_QUOTE_NOT_FOUND')
    return True

CITE={"type":"object","additionalProperties":False,"required":["documentSha256","page","quote"],"properties":{"documentSha256":{"type":"string"},"page":{"type":"integer"},"quote":{"type":"string"}}}
SEMANTIC_SCHEMA={"type":"object","additionalProperties":False,"required":["documentSha256","reviewedPages","reportType","reportDate","publisherCitation","dateCitation","relevanceCitation","epsRows"],"properties":{"documentSha256":{"type":"string"},"reviewedPages":{"type":"array","items":{"type":"integer"}},"reportType":{"type":"string","enum":["direct-company","industry-relevant","other-or-uncertain"]},"reportDate":{"type":"string"},"publisherCitation":{"anyOf":[CITE,{"type":"null"}]},"dateCitation":{"anyOf":[CITE,{"type":"null"}]},"relevanceCitation":{"anyOf":[CITE,{"type":"null"}]},"epsRows":{"type":"array","items":{"type":"object","additionalProperties":False,"required":["fiscalYear","eps","basis","valueCitation","yearCitation"],"properties":{"fiscalYear":{"type":"integer"},"eps":{"type":"number"},"basis":{"type":"string","enum":["ordinary","adjusted","unclear"]},"valueCitation":CITE,"yearCitation":CITE}}}}}


def date_anchored(q, dt):
    y,mo,day=dt.year,dt.month,dt.day
    # Gregorian ISO/slash and ROC year with separators, plus explicit English month name.
    for year in (y,y-1911):
        if re.search(r'(?<!\d)'+str(year)+r'\s*(?:年|[/.-])\s*0?'+str(mo)+r'\s*(?:月|[/.-])\s*0?'+str(day)+r'(?!\d)',q):return True
    month=r'(?:'+calendar.month_name[mo]+'|'+calendar.month_abbr[mo]+r'\.?)'
    return bool(re.search(r'\b'+month+r'\s+0?'+str(day)+r'\s*,?\s*'+str(y)+r'\b',q,re.I) or re.search(r'(?<!\d)0?'+str(day)+r'\s+'+month+r'\s*,?\s*'+str(y)+r'\b',q,re.I))

LINE_CITE={'type':'object','additionalProperties':False,'required':['page','lineStart','lineEnd'],'properties':{'page':{'type':'integer'},'lineStart':{'type':'integer'},'lineEnd':{'type':'integer'}}}
def line_schema():
    schema=copy.deepcopy(SEMANTIC_SCHEMA)
    del schema['properties']['documentSha256'];schema['required'].remove('documentSha256')
    for k in ('publisherCitation','dateCitation','relevanceCitation'):schema['properties'][k]={'anyOf':[LINE_CITE,{'type':'null'}]}
    for k in ('valueCitation','yearCitation'):schema['properties']['epsRows']['items']['properties'][k]=LINE_CITE
    return schema


def bind_line_proposal(answer,digest,pages):
    require(not list(Draft202012Validator(line_schema()).iter_errors(answer)),'BROKER_LINE_PROPOSAL_SEMANTIC_SCHEMA')
    def resolve(c):
        if c is None:return None
        page=c['page'];first=c['lineStart'];last=c['lineEnd']
        require(page in pages[digest],'BROKER_LINE_PAGE_INVALID');lines=pages[digest][page].splitlines()
        require(1<=first<=last<=len(lines) and last-first<10,'BROKER_LINE_RANGE_INVALID')
        q='\n'.join(lines[first-1:last]);require(4<=len(q)<=4000,'BROKER_LINE_QUOTE_SIZE')
        return {'documentSha256':digest,'page':page,'quote':q}
    out=copy.deepcopy(answer);out['documentSha256']=digest
    for k in ('publisherCitation','dateCitation','relevanceCitation'):out[k]=resolve(out[k])
    for row in out['epsRows']:
        for k in ('valueCitation','yearCitation'):row[k]=resolve(row[k])
    return out

def validate_proposal(answer,digest,pages,ticker,name,as_of):
    require(not list(Draft202012Validator(SEMANTIC_SCHEMA).iter_errors(answer)),'BROKER_PROPOSAL_SEMANTIC_SCHEMA')
    require(answer['documentSha256']==digest and answer['reviewedPages']==list(pages[digest]),'BROKER_PROPOSAL_PAGE_COVERAGE')
    def cite(c):
        require(c['documentSha256']==digest,'BROKER_PROPOSAL_WRONG_DOCUMENT');verify_quote(pages,c)
    for key in ('publisherCitation','dateCitation','relevanceCitation'):
        if answer[key] is not None: cite(answer[key])
    classification=answer['reportType']
    if classification!='other-or-uncertain':
        require(all(answer[k] for k in ('publisherCitation','dateCitation','relevanceCitation')),'BROKER_CLASSIFICATION_UNSUPPORTED')
        text=answer['relevanceCitation']['quote']; require((name and name in text) or re.search(r'(?<!\d)'+re.escape(ticker)+r'(?!\d)',text),'BROKER_COMPANY_NOT_ANCHORED')
        try: dt=date.fromisoformat(answer['reportDate']); cutoff=date.fromisoformat(as_of)
        except ValueError as e: raise DataError('BROKER_REPORT_DATE_INVALID') from e
        q=answer['dateCitation']['quote']; require(dt<=cutoff and date_anchored(q,dt),'BROKER_DATE_NOT_ANCHORED')
    else: require(not answer['epsRows'],'BROKER_UNCERTAIN_HAS_FORECAST')
    seen=set()
    for row in answer['epsRows']:
        cite(row['valueCitation']);cite(row['yearCitation']); y=row['fiscalYear']; basis=row['basis']; eps=Decimal(str(row['eps']));
        require(date.fromisoformat(answer['reportDate']).year<=y<=date.fromisoformat(answer['reportDate']).year+4 and eps.is_finite() and abs(eps)<100000,'BROKER_EPS_RANGE_INVALID')
        require((y,basis) not in seen,'BROKER_DUPLICATE_EPS_ROW');seen.add((y,basis))
        year=row['yearCitation']['quote']
        explicit=bool(re.search(r'(?<!\d)'+str(y)+r'(?!\d)',year) or re.search(r'(?<!\d)'+str(y-2000)+r'\s*[FEfe](?!\w)',year))
        if not explicit:
            # A short-year sequence is valid only when the EPS clause itself
            # explicitly repeats that sequence and provides an ordered value per year.
            seq=r'(?<!\d)(\d{2}(?:\s*[/、與]\s*\d{2}){1,3})\s*年'
            declared=[int(v)+2000 for m in re.finditer(seq,year) for v in re.findall(r'\d{2}',m.group(1))]
            require(y in declared,'BROKER_YEAR_NOT_ANCHORED')
            num=r'[-−]?\d+(?:\.\d+)?'
            clause=seq+r'\s*(?:預估)?(?:稅後)?\s*EPS\s*(?:分別)?\s*(?:為|[:：])\s*('+num+r'(?:\s*元?\s*[/、與]\s*'+num+r'){1,3})'
            matches=[]
            for hit in re.finditer(clause,row['valueCitation']['quote'],re.I):
                years=[int(n)+2000 for n in re.findall(r'\d{2}',hit.group(1))]
                values=[Decimal(n.replace('−','-')) for n in re.findall(num,hit.group(2))]
                if len(years)==len(values) and y in years:matches.append(values[years.index(y)])
            require(len(matches)==1 and matches[0]==eps,'BROKER_SHORT_YEAR_EPS_MAPPING_MISMATCH')
        quote=row['valueCitation']['quote']; nums=[]
        for n in re.findall(r'(?<![\d.])[-−]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?(?![\d.])',quote):
            try: nums.append(Decimal(n.replace(',','').replace('−','-')))
            except InvalidOperation: pass
        require(eps in nums and re.search(r'EPS|每股盈餘|每股稅後純益|每股淨利',quote,re.I),'BROKER_EPS_NOT_ANCHORED')
        require(row['valueCitation']['page']==row['yearCitation']['page'],'BROKER_YEAR_VALUE_PAGE_MISMATCH')
    return answer



INDEPENDENT_SCHEMA={'type':'object','additionalProperties':False,'required':['documentSha256','reviewedPages','reportVerdict','reportReason','publisherName','publisherCitation','rows'],'properties':{'documentSha256':{'type':'string'},'reviewedPages':{'type':'array','items':{'type':'integer'}},'reportVerdict':{'enum':['PASS','BLOCKED']},'reportReason':{'type':'string'},'publisherName':{'type':'string'},'publisherCitation':{'anyOf':[CITE,{'type':'null'}]},'rows':{'type':'array','items':{'type':'object','required':['index','verdict','reason'],'additionalProperties':False,'properties':{'index':{'type':'integer'},'verdict':{'enum':['PASS','BLOCKED']},'reason':{'type':'string'}}}}}}

def publisher_key(text):return re.sub(r'[^\w]','',unicodedata.normalize('NFKC',text).casefold())

def review_line_schema():
    sc=copy.deepcopy(INDEPENDENT_SCHEMA);sc['properties']['publisherCitation']={'anyOf':[LINE_CITE,{'type':'null'}]};sc['required'].remove('documentSha256');del sc['properties']['documentSha256'];return sc

def bind_review_line(answer,h,pages):
    require(not list(Draft202012Validator(review_line_schema()).iter_errors(answer)),'BROKER_INDEPENDENT_LINE_INDEPENDENT_SCHEMA')
    a=copy.deepcopy(answer);a['documentSha256']=h;c=a['publisherCitation']
    if c is not None:
        n=c['page'];require(n in pages[h],'BROKER_INDEPENDENT_LINE_PAGE');lines=pages[h][n].splitlines();first=c['lineStart'];last=c['lineEnd']
        require(1<=first<=last<=len(lines) and last-first<10,'BROKER_INDEPENDENT_LINE_RANGE');q='\n'.join(lines[first-1:last]);require(4<=len(q)<=4000,'BROKER_INDEPENDENT_LINE_QUOTE_SIZE');a['publisherCitation']={'documentSha256':h,'page':n,'quote':q}
    return a

def bind_review(proposal,answer,pages,ticker,name,as_of):
    h=proposal['documentSha256'];validate_proposal(proposal,h,pages,ticker,name,as_of)
    require(not list(Draft202012Validator(INDEPENDENT_SCHEMA).iter_errors(answer)),'BROKER_INDEPENDENT_INDEPENDENT_SCHEMA')
    require(answer['documentSha256']==h and answer['reviewedPages']==list(pages[h]),'BROKER_INDEPENDENT_PAGE_COVERAGE')
    require(sorted(x['index'] for x in answer['rows'])==list(range(len(proposal['epsRows']))),'BROKER_INDEPENDENT_ROW_COVERAGE')
    if answer['reportVerdict']=='PASS':
        require(proposal['reportType']!='other-or-uncertain' and answer['publisherCitation'] is not None,'BROKER_INDEPENDENT_REPORT_UNSUPPORTED')
        c=answer['publisherCitation'];require(c['documentSha256']==h,'BROKER_INDEPENDENT_DOCUMENT_MISMATCH');verify_quote(pages,c)
        key=publisher_key(answer['publisherName']);require(2<=len(key)<=80 and key in publisher_key(c['quote']),'BROKER_PUBLISHER_UNANCHORED')
    else:
        require(all(x['verdict']=='BLOCKED' for x in answer['rows']),'BROKER_REJECTED_REPORT_ROWS_CANNOT_PASS')
    return answer



def aggregate(inventory,pages,pairs,ticker,name,as_of,latest_financial_release=None):
    allowed={x['documentSha256'] for x in inventory['documents']};seen=set();valid=0;cohorts=defaultdict(list);excluded=[]
    for proposal,review in pairs:
        h=proposal['documentSha256'];require(h in allowed and h not in seen,'BROKER_AGGREGATE_DUPLICATE_OR_UNKNOWN'); seen.add(h)
        bind_review(proposal,review,pages,ticker,name,as_of)
        if review['reportVerdict']!='PASS':excluded.append({'documentSha256':h,'reason':'INDEPENDENT_REPORT_BLOCKED'});continue
        valid+=1; key=publisher_key(review['publisherName']);dt=proposal['reportDate']; approved={r['index'] for r in review['rows'] if r['verdict']=='PASS'}
        for i,row in enumerate(proposal['epsRows']):
            if i not in approved or row['basis']!='ordinary' or proposal['reportType']!='direct-company':continue
            cohorts[(key,row['fiscalYear'])].append((dt,Decimal(str(row['eps'])),h))
    cutoff=None
    if latest_financial_release is not None:
        cutoff=date.fromisoformat(latest_financial_release).isoformat();require(cutoff<=as_of,'BROKER_FINANCIAL_CUTOFF_FUTURE')
    latest=[]; historical=[]
    for (key,year),rows in cohorts.items():
        dt=max(x[0] for x in rows); selected=[x for x in rows if x[0]==dt];vals={x[1] for x in selected}
        if len(vals)>1:excluded.append({'documentSha256':selected[0][2],'reason':'SAME_PUBLISHER_DATE_CONFLICT','year':year});continue
        x={'publisherKeyPrivate':key,'year':year,'date':dt,'value':str(next(iter(vals))),'documentSha256':selected[0][2]}
        historical.append(x)
        if cutoff and dt>=cutoff:latest.append(x)
    def summaries(rows):
        out=[]
        for y in sorted({x['year'] for x in rows}):
            group=[x for x in rows if x['year']==y]; values=[Decimal(x['value']) for x in group];n=len(values)
            out.append({'fiscalYear':y,'sampleCount':n,'sampleDateFrom':min(x['date'] for x in group),'sampleDateTo':max(x['date'] for x in group),'median':str(median(values).quantize(Decimal('.01'),rounding=ROUND_HALF_UP)) if n>=2 else None,'singleHistoricalIllustration':str(values[0]) if n==1 else None,'min':str(min(values)) if n>=2 else None,'max':str(max(values)) if n>=2 else None})
        return out
    return {'schema':'private-broker-aggregate-v1','allCandidateDocuments':len(allowed),'independentlyReviewedDocuments':len(seen),'validBrokerReports':valid,'overallFiveReportThresholdMet':valid>=5,'allDocumentsReviewed':seen==allowed,'missingDocuments':len(allowed-seen),'latestFinancialRelease':cutoff,'latestComparable':summaries(latest),'historicLatestPerPublisher':summaries(historical),'aggregationPolicy':'ordinary direct-company; one newest exact publisher name per year; mixed dates and older report not described as current consensus','privateExclusions':excluded,'privateSelectedRows':historical,'releaseEligible':False}

TWO=Decimal('.01')
def money(v):return float(Decimal(str(v)).quantize(TWO,rounding=ROUND_HALF_UP))

def project_broker_study(summary,as_of):
    require(summary.get('schema')=='private-broker-aggregate-v1' and summary.get('releaseEligible') is False,'BROKER_PROJECTION_INVALID')
    count=summary['allCandidateDocuments'];reviewed=summary['independentlyReviewedDocuments'];valid=summary['validBrokerReports']
    require(all(type(n) is int for n in (count,reviewed,valid)) and 0<=valid<=reviewed<=count and valid>=5,'BROKER_MINIMUM_FIVE_VALID_REPORTS')
    if 'terminal' in summary:require(summary['terminal'] is True and summary['terminalDocuments']==count,'BROKER_STAGE_NONTERMINAL')
    cutoff=summary.get('latestFinancialRelease')
    if cutoff:require(date.fromisoformat(cutoff)<=date.fromisoformat(as_of),'BROKER_PROJECTION_FUTURE_CUTOFF')
    def rows(values,latest=False):
        out=[];seen=set()
        for v in values:
            n=v['sampleCount'];fy=v['fiscalYear'];lo=v['sampleDateFrom'];hi=v['sampleDateTo'];require(type(n) is int and 1<=n<=valid and type(fy) is int and 2000<=fy<=2100 and fy not in seen,'BROKER_PROJECTION_ROW_INVALID');seen.add(fy)
            require(date.fromisoformat(lo)<=date.fromisoformat(hi)<=date.fromisoformat(as_of) and (not latest or cutoff and lo>=cutoff),'BROKER_PROJECTION_DATE_INVALID')
            fields={k:None if v.get(k) is None else money(v[k]) for k in ('median','singleHistoricalIllustration','min','max')}
            require(all(x is None or math.isfinite(x) for x in fields.values()),'BROKER_PROJECTION_VALUE_INVALID')
            if n==1:require(fields['median'] is None and fields['singleHistoricalIllustration'] is not None and fields['min'] is None and fields['max'] is None,'BROKER_SINGLE_SAMPLE_NOT_CONSENSUS')
            else:require(fields['singleHistoricalIllustration'] is None and all(fields[k] is not None for k in ('min','median','max')) and fields['min']<=fields['median']<=fields['max'],'BROKER_AGGREGATE_RANGE_INVALID')
            out.append({'fiscalYear':fy,'sampleCount':n,'sampleDateFrom':lo,'sampleDateTo':hi,'median':fields['median'],'singleEstimate':fields['singleHistoricalIllustration'],'min':fields['min'],'max':fields['max']})
        return sorted(out,key=lambda x:x['fiscalYear'])
    history=rows(summary['historicLatestPerPublisher']);current=rows(summary['latestComparable'],True)
    require(not current or cutoff is not None,'BROKER_PROJECTION_NO_CUTOFF')
    year=date.fromisoformat(as_of).year+1
    def pick(group):
        future=[x for x in group if x['fiscalYear']>=year and (x['median'] if x['median'] is not None else x['singleEstimate'])>0]
        return future[0] if future else None
    chosen=pick(current) or pick(history);require(chosen is not None,'BROKER_NO_POSITIVE_FUTURE_EPS_REFERENCE')
    cohort='latestComparable' if chosen in current else 'historicalReference';base=chosen['median'] if chosen['median'] is not None else chosen['singleEstimate']
    b=Decimal(str(base)); axes=[money(b*Decimal('.90')),money(b),money(b*Decimal('1.10'))];multiples=[10,15,20]
    require(0<axes[0]<axes[1]<axes[2],'BROKER_SENSITIVITY_AXIS_INVALID')
    study={'asOf':as_of,'latestFinancialRelease':cutoff,'allCandidateDocuments':count,'independentlyReviewedDocuments':reviewed,'validBrokerReports':valid,'excludedOrUnverifiedDocuments':count-valid,'historicalReference':history,'latestComparable':current,'sensitivityCohort':cohort,'basis':'ordinary','method':'同年度同券商取最新一筆；日期及樣本分開；單筆不是共識。'}
    sensitivity={'year':chosen['fiscalYear'],'eps':axes,'multiples':multiples,'note':'以可核實券商預估中位數或單筆歷史參考為中心，±10%為試算假設；10/15/20倍為假設本益比，不是券商目標價。'}
    return study,sensitivity
