"""LK V1.1 financial row scope: exact original statement and EPS-note pages.
This is evidence selection, not financial independent-review approval.
All full original source excerpts remain covered by normal source review.
"""
import re,unicodedata
from .hashing import sha256_text
from .epc_monthly_reference import require

def norm(s):return unicodedata.normalize("NFKC",s)
def period_label(period):
    y=int(period[:4])-1911
    if period.endswith("FY"):return f"{y}年度"
    q=int(period[-1]);begin=1 if "YTD" in period else 3*q-2;end=3*q
    return f"{y}年{begin}月1日至{end}月{31 if end in (3,12) else 30}日"

def statement(pages,period,revenue):
    label=period_label(period);candidates=[]
    for page,text in pages.items():
        lines=norm(text).splitlines()
        headers=[l for l in lines if label in l and (re.search(r"\d{3}年度",l) if period.endswith("FY") else re.search(r"\d{3}年\d+月1日至\d+月\d+日",l))]
        rows=[l for l in lines if l.startswith("4000 營業收入 ")]
        if len(headers)!=1 or len(rows)!=1 or not any("亞翔工程股份有限公司及子公司" in l for l in lines) or not any("合併綜合損益表" in l for l in lines) or not any("單位:" in l and "新台幣仟元" in l for l in lines):continue
        periods=re.findall(r"\d{3}年度" if period.endswith("FY") else r"\d{3}年\d+月1日至\d+月\d+日",headers[0]);vals=re.findall(r"\$\s*([0-9,]+)\s+100(?:\s|$)",rows[0])
        if len(periods)!=len(vals) or periods.count(label)!=1:continue
        if int(vals[periods.index(label)].replace(",",""))==round(revenue*1000):candidates.append(page)
    require(len(candidates)==1,"LK_FINANCIAL_RAW_STATEMENT_PERIOD_AMOUNT")
    return candidates[0]

def note(pages,amount,shares,eps):
    # The three canonical EPS-note fields must be on a single original basic
    # EPS note page, not coincidental numbers scattered across unrelated notes.
    aa=f"{round(amount*1000):,}";ss=f"{round(shares*1000):,}";ee=f"{eps:.2f}"
    found=[]
    for page,text in pages.items():
        t=norm(text)
        if not re.search(r"基\s*本\s*每\s*股\s*盈\s*餘",t):continue
        for line in t.splitlines():
            if aa in line and ss in line and re.search(r"(?<![\d.])"+re.escape(ee)+r"(?![\d.])",line):
                found.append(page);break
    require(len(found)==1,"LK_FINANCIAL_RAW_EPS_NOTE")
    return found[0]

def financial_scopes(pkg,raw_by_id,selected):
    require(pkg.get("schemaVersion")=="1.1.0" and pkg["company"]["slug"]=="lk-6139" and pkg["company"]["ticker"]=="6139","LK_FINANCIAL_SCOPE")
    sources={s["id"]:s for s in pkg["sources"]};eq={r["period"]:r for r in pkg["earningsQuality"]["periods"]};actual={r["period"]:r for r in pkg["actuals"]}
    all_scopes={};cache={}
    def source_pages(sid):
        if sid not in cache:
            raw=raw_by_id[sid];base=selected[sid];s=sources[sid];require(raw["evidenceClass"]==base["evidenceClass"]==s["evidenceClass"]=="official" and raw["fileSha256"]==base["fileSha256"] and raw["fileSha256"] in s["notes"] and sha256_text(raw["excerpt"])==raw["textSha256"] and sha256_text(base["excerpt"])==base["citedExcerptSha256"],"LK_FINANCIAL_SOURCE_HASH")
            parts=re.split(r"(?m)^\[Page (\d+)\]\n",raw["excerpt"]);ns=list(map(int,parts[1::2]));require(ns==list(range(1,len(ns)+1)),"LK_FINANCIAL_SOURCE_PAGES")
            cache[sid]=dict(zip(ns,parts[2::2]))
        return cache[sid]
    for collection,rows in (("earningsQuality",pkg["earningsQuality"]["periods"]),("actuals",pkg["actuals"])):
        for r in rows:
            period=r["period"];ids=r["sourceIds"];scope={};er=eq[period]
            require(r["currency"]=="TWD" and r["scale"]=="million" and er["shareholdersEquity"] is None,"LK_FINANCIAL_BASIS")
            for sid in ids:
                pages=source_pages(sid);s=sources[sid];base=selected[sid]
                if period.endswith("Q4") and actual[period]["evidenceClass"]=="research_inference":
                    year=period[:4];annual=year+"FY";ytd=year+"YTDQ3";asrc=actual[period]["epsCalculation"];matches=re.findall(r"p\.(\d+)",asrc["numerator"]["location"])
                    require(len(matches)==2 and len(ids)==2,"LK_FINANCIAL_Q4_DERIVATION")
                    if annual in s["coveredPeriods"]:basis=annual;revenue=actual[annual]["revenue"];ep=int(matches[0])
                    else:
                        require(ytd in s["coveredPeriods"],"LK_FINANCIAL_Q4_YTD_SOURCE")
                        basis=ytd;revenue=sum(actual[f"{year}Q{i}"]["revenue"] for i in (1,2,3));ep=int(matches[1])
                    inc=statement(pages,basis,revenue)
                    from decimal import Decimal,ROUND_HALF_UP
                    from calendar import isleap
                    ae=eq[annual]
                    if basis==annual:
                        numer,denom,eps=ae["netIncomeAttributable"],ae["weightedAverageShares"],ae["reportedEps"]
                    else:
                        # FY less Q4 gives 9M parent profit; invert the day-weighted
                        # denominator derivation to the disclosed rounded thousand shares.
                        days=366 if isleap(int(year)) else 365
                        D=lambda x:Decimal(str(x))
                        n=D(ae["netIncomeAttributable"])*1000-D(asrc["numerator"]["value"])
                        d=(D(ae["weightedAverageShares"])*1000*days-D(asrc["denominator"]["value"])*92)/(days-92)
                        d=d.quantize(Decimal("1"),rounding=ROUND_HALF_UP)
                        numer,denom,eps=float(n/1000),float(d/1000),float((n/d).quantize(Decimal(".01"),rounding=ROUND_HALF_UP))
                        if ytd in eq:
                            y=eq[ytd];require((round(y["netIncomeAttributable"]*1000),round(y["weightedAverageShares"]*1000),y["reportedEps"])==(int(n),int(d),eps),"LK_FINANCIAL_Q4_YTD_IDENTITY")
                    require(note(pages,numer,denom,eps)==ep,"LK_FINANCIAL_Q4_EPS_PAGE")
                    # The canonical derivation and source period are explicit;
                    # full FY and 9M original EPS note pages are retained.
                else:
                    basis=period;require(basis in s["coveredPeriods"],"LK_FINANCIAL_PERIOD_COVERAGE")
                    inc=statement(pages,basis,r["revenue"]);ep=note(pages,er["netIncomeAttributable"],er["weightedAverageShares"],er["reportedEps"])
                pp=sorted({inc,ep});excerpt="Exact original consolidated statutory income statement and basic EPS note, physical PDF pages. Source financial period: "+basis+". All remaining source pages preserved in normal source review.\n"+"\n\n".join(f"[Page {n}]\n"+pages[n].strip() for n in pp)
                scope[sid]={**base,"excerpt":excerpt,"citedPdfPages":pp,"citedExcerptSha256":sha256_text(excerpt),"coverage":"epc_lk_exact_financial_and_eps_note","completeOriginalScopeSha256":base["citedExcerptSha256"],"originalPageSha256":{str(n):sha256_text(pages[n]) for n in pp},"financialPeriod":basis}
            require(set(scope)==set(ids),"LK_FINANCIAL_SCOPE_COVERAGE")
            all_scopes[collection+"."+r["id"]]=scope
    return all_scopes

def reconciliation_scope(pkg,row,check,selected,financial):
    """All LK quarter checks: exact monthly source row and full statutory row/header.
    Use only previously validated raw financial pages; not a substitute for complete P&L review.
    """
    require(pkg["company"]["slug"]=="lk-6139" and pkg["company"]["ticker"]=="6139" and row["quarter"] in (1,2,3,4),"LK_MONTHLY_SCOPE_IDENTITY")
    if check.get("status")=="WARN_CROSS_SOURCE_REFERENCE":return None
    yr,q=row["fiscalYear"],row["quarter"]
    months=[m for m in pkg["monthlyRevenue"] if m["year"]==yr and (q-1)*3+1<=m["month"]<=q*3]
    require(len(months)==3 and len({m["month"] for m in months})==3,"LK_MONTHLY_SCOPE_MONTHS")
    rows=[row]
    if q==4 and row["evidenceClass"]=="research_inference":
        rows.extend(a for a in pkg["actuals"] if a["period"] in {f"{yr}FY",f"{yr}Q1",f"{yr}Q2",f"{yr}Q3"})
        require(len(rows)==5,"LK_MONTHLY_SCOPE_PARENTS")
    expected=set(s for r in [*months,*rows] for s in r["sourceIds"])
    require(expected==set(check["sourceIds"]) and len(expected)==len(check["sourceIds"]),"LK_MONTHLY_SCOPE_SOURCES")
    result={}
    for sid in sorted(expected):
        base=selected[sid]
        proofs=[financial["actuals."+r["id"]][sid] for r in rows if sid in r["sourceIds"]]
        if not proofs:
            require(not base.get("citedPdfPages"),"LK_MONTHLY_SCOPE_RAW_ROW");result[sid]=base;continue
        pieces={};orig={}
        for e in proofs:
            pp=9 if e["financialPeriod"].endswith("FY") else 6
            parts=re.split(r"(?m)^\[Page (\d+)\]\n",e["excerpt"]);pg=dict(zip(map(int,parts[1::2]),parts[2::2]))[pp]
            lines=pg.splitlines();label=period_label(e["financialPeriod"])
            header=[l for l in lines if label in norm(l) and (re.search(r"\d{3}年度",norm(l)) if pp==9 else re.search(r"\d{3}年\d+月1日至\d+月\d+日",norm(l)))]
            raw=[l for l in lines if norm(l).startswith("4000 營業收入 ")]
            unit=[l for l in lines if "單位:" in norm(l) and "新台幣仟元" in norm(l)]
            issuer=[l for l in lines if "亞翔工程股份有限公司及子公司" in norm(l)]
            title=[l for l in lines if "合併綜合損益表" in norm(l)]
            require(all(len(z)==1 for z in (header,raw,unit,issuer,title)),"LK_MONTHLY_SCOPE_EXACT_HEADER")
            pieces[pp]="\n".join([*issuer,*title,*unit,*header,*raw]);orig[str(pp)]=e["originalPageSha256"][str(pp)]
        excerpt="Exact issuer statutory revenue row and period columns, original physical page(s). The full original statement is covered in financial row scopes.\n"+"\n".join(f"[Page {pg}]\n"+v for pg,v in pieces.items())
        result[sid]={**base,"excerpt":excerpt,"citedPdfPages":sorted(pieces),"citedExcerptSha256":sha256_text(excerpt),"coverage":"epc_lk_reconciliation_original_statement_exact_row","completeOriginalScopeSha256":base["citedExcerptSha256"],"originalPageSha256":orig}
    require(set(result)==expected,"LK_MONTHLY_SCOPE_COVERAGE")
    return result
