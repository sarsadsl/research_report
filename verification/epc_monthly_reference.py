"""Versioned, exact-source cross-reporting-basis disclosure. Never a same-basis tolerance waiver.
Current verified profile: LK statutory 2025Q4 FY-minus-9M vs monthly report reference.
Require private original receipts; future issuers require independently validated profiles.
"""
import re
from decimal import Decimal
from .hashing import sha256_text, sha256_canonical

STATUS="WARN_CROSS_SOURCE_REFERENCE"
CLAIM="lk-2025q4-monthly-statutory-discrepancy"
MONTHS={9:"lk-6139-mops-month-2025-09",10:"lk-6139-mops-month-2025-10",11:"lk-6139-mops-month-2025-11",12:"lk-6139-mops-month-2025-12"}
FY="lk-2025fy"
YTD="lk-2025q3"
ISSUER="lk-6139-issuer-monthly-2025-reconciliation"
BOARD="lk-6139-fy2025-board-revenue-confirmation"
BOARD_URL="https://www.lkeng.com.tw/tw/news/content/%E5%85%AC%E5%91%8A%E6%9C%AC%E5%85%AC%E5%8F%B8114%E5%B9%B4%E7%AC%AC4%E5%AD%A3%E5%90%88%E4%BD%B5%E8%B2%A1%E5%8B%99%E5%A0%B1%E5%91%8A%E6%A5%AD%E7%B6%93%E6%8F%90%E5%A0%B1%E8%91%A3%E4%BA%8B%E6%9C%83%E9%80%9A%E9%81%8E"
PINS={
 FY:("https://www.lkeng.com.tw/uploads/images/InvestorRelations/QuartRP/2025/QuartRP202504.pdf","0f19737f31e01c03aa155444c594b3086bdabc13208c3be559c6042ddb60dca9"),
 YTD:("https://www.lkeng.com.tw/uploads/images/InvestorRelations/QuartRP/2025/QuartRP202503.pdf","9f4eb12593167a997ce8ffde44759889fbfa2a730e883d5b3473011fbd7a5d09"),
 ISSUER:("https://www.lkeng.com.tw/tw/finance/month/2025%E5%B9%B4","0a8e6ecf8000b72d42a8946f122774af70b595008972ce5b321ecbbc4b016fcc"),
 BOARD:(BOARD_URL,"2ad03b09d97717b4f00137aa041fe7c8d9d03831a5c2581a220adf258279dff6"),
 MONTHS[9]:("https://mopsov.twse.com.tw/nas/t21/sii/t21sc03_114_9_0.html","60fd8d3c8d0fd5854a4f23ef925e9f2ae964bdf67154c057bf6756354eb9e934"),
 MONTHS[10]:("https://mopsov.twse.com.tw/nas/t21/sii/t21sc03_114_10_0.html","41b13621c025fc33229aa3bc5c24d08278766420230b6c459a92d705d25a612e"),
 MONTHS[11]:("https://mopsov.twse.com.tw/nas/t21/sii/t21sc03_114_11_0.html","205a9a1dabc925fb484ca2fedc185916463792c5995b8b9f496d9c1d87332477"),
 MONTHS[12]:("https://mopsov.twse.com.tw/nas/t21/sii/t21sc03_114_12_0.html","c9d37fc3422f1531b1884a6386342dc52c28181146c4721e11bc036cb1c36bdf"),
}

def require(ok,msg):
    if not ok:raise ValueError(msg)

def exact_excerpt(sid,sources,evidence):
    s=sources[sid];r=evidence["internalExcerpts"][sid]
    checks=[c for c in evidence["checks"] if c.get("id")==f"source.evidence.{sid}"]
    pub=[c for c in evidence["publicSourceRecords"] if c.get("sourceId")==sid]
    require(len(checks)==len(pub)==1 and checks[0]["status"]==pub[0]["status"]=="PASS","SOURCE_NOT_AVAILABLE")
    require(s["evidenceClass"]==r["evidenceClass"]==pub[0]["evidenceClass"]=="official" and not r["restricted"] and not pub[0]["restricted"] and pub[0]["hasLocalEvidenceFile"],"SOURCE_NOT_OFFICIAL")
    require(pub[0]["nodeSha256"]==sha256_canonical(s) and r["fileSha256"]==pub[0]["fileSha256"]==checks[0]["sha256"] and r["fileSha256"] in s["notes"] and r["textSha256"]==pub[0]["textSha256"]==sha256_text(r["excerpt"]),"SOURCE_HASH")
    require(sid in PINS and (s["url"],r["fileSha256"])==PINS[sid],"SOURCE_PIN")
    require(sid not in evidence.get("missingRequiredSources",[]),"SOURCE_MISSING")
    return r["excerpt"]

def page_amount(text,page,col,cols):
    parts=re.split(r"(?m)^\[Page (\d+)\]\n",text)
    pages=dict(zip(map(int,parts[1::2]),parts[2::2]))
    lines=pages[page].splitlines()
    require(any("單位：新台幣仟元" in t for t in lines[:4]),"STATUTORY_UNIT")
    revenues=[l for l in lines if l.startswith("4000 營業收入 ")]
    require(len(revenues)==1,"STATUTORY_ROW")
    values=re.findall(r"\$\s*([0-9,]+)\s+100(?:\s|$)",revenues[0])
    require(len(values)==cols,"STATUTORY_COLUMNS")
    return int(values[col].replace(",",""))

def verify_reference_difference(pkg,act,month_items,evidence,expected_q_rev,actual_rev,pct_diff,source_ids):
    # No generic acceptance for arbitrary different amounts or a candidate assertion.
    try:
        require(pkg.get("schemaVersion")=="1.1.0" and pkg["company"]["slug"]=="lk-6139" and pkg["company"]["ticker"]=="6139","PROFILE")
        require(act["period"]=="2025Q4" and act["currency"]=="TWD" and act["scale"]=="million" and act["evidenceClass"]=="research_inference" and set(act["sourceIds"])=={FY,YTD},"STATUTORY_PERIOD")
        sources={s["id"]:s for s in pkg["sources"]}; cs=[c for c in pkg["claims"] if c["id"]==CLAIM]
        require(len(cs)==1 and cs[0]["evidenceClass"]=="research_inference" and set(cs[0]["sourceIds"])==set(MONTHS.values())|{FY,YTD,ISSUER,BOARD},"DISCLOSURE_BINDING")
        c=cs[0];require(sources[BOARD]["publishedDate"]=="2026-03-13" and sources[BOARD]["coveredPeriods"]==["2025FY"] and sources[BOARD]["publishedDate"]<=pkg["asOfDate"],"BOARD_DATE")
        require(sources[FY]["coveredPeriods"]==["2024FY","2025FY"] and "2025YTDQ3" in sources[YTD]["coveredPeriods"],"STATUTORY_PERIOD_SOURCE")
        require(len(month_items)==3 and [m["month"] for m in month_items]==[10,11,12],"MONTHLY_PERIOD")
        excerpts={sid:exact_excerpt(sid,sources,evidence) for sid in c["sourceIds"]}
        # Monthly self-reported original rows and independent issuer monthly table.
        vals=[]
        for n in (9,10,11,12):
            matches=[m for m in pkg["monthlyRevenue"] if m["year"]==2025 and m["month"]==n]
            require(len(matches)==1,"MONTHLY_PERIOD_DUPLICATE")
            m=matches[0];sid=MONTHS[n];require(m["currency"]=="TWD" and m["scale"]=="thousand" and m["evidenceClass"]=="official" and m["sourceIds"]==[sid] and sources[sid]["coveredPeriods"]==[f"2025-{n:02}"],"MONTHLY_BASIS")
            val=m["revenue"];require(isinstance(val,int) and val>0,"MONTHLY_VALUE")
            rows=[l for l in excerpts[sid].splitlines() if re.match(r"^6139[^0-9]+",l)]
            require(len(rows)==1 and re.match(r"^6139[^0-9]+"+re.escape(f"{val:,}"),rows[0]),"MOPS_ORIGINAL_ROW")
            require(len(re.findall(r"(?m)^"+str(n)+r"月"+re.escape(f"{val:,}")+r"\.",excerpts[ISSUER]))==1,"ISSUER_ORIGINAL_ROW")
            if n>=10:vals.append(val)
        fy=page_amount(excerpts[FY],9,0,2);nine=page_amount(excerpts[YTD],6,2,4)
        board=excerpts[BOARD];require("事實發生日115/03/13" in board and "114/01/01~114/12/31" in board and "6139" in board and f"4.1月1日累計至本期止營業收入(仟元):{fy:,}" in board,"BOARD_ORIGINAL_AMOUNT")
        q4=fy-nine;monthly=sum(vals);diff=q4-monthly
        require(q4>0 and monthly>0 and diff>0 and Decimal(str(actual_rev))*1000==q4 and Decimal(str(expected_q_rev))*1000==monthly,"RECOMPUTE_AMOUNT")
        pct=Decimal(diff)/Decimal(q4)*100;require(abs(float(pct)-pct_diff)<1e-7 and pct>1,"RECOMPUTE_PERCENT")
        # Require explicit public disclosure of both basis and actual figures; not just an approval field.
        # Exact generated disclosure prevents a claim from retaining disclaimer tokens
        # while appending a contradictory invented cause or alleged monthly correction.
        allvals=[]
        for n in range(1,13):
            matches=[m for m in pkg["monthlyRevenue"] if m["year"]==2025 and m["month"]==n]
            require(len(matches)==1 and matches[0]["currency"]=="TWD" and matches[0]["scale"]=="thousand" and matches[0]["evidenceClass"]=="official","ISSUER_FULL_YEAR_BASIS")
            v=matches[0]["revenue"];require(isinstance(v,int) and v>0 and len(re.findall(r"(?m)^"+str(n)+r"月"+re.escape(f"{v:,}")+r"\.",excerpts[ISSUER]))==1,"ISSUER_FULL_YEAR_ROW")
            allvals.append(v)
        yi=lambda v:f"{Decimal(v)/100000:.5f}"
        expected=(f"2025Q4月營收公告10/11/12月自結合計{yi(monthly)}億元（{monthly:,}千元），法定財報全年{yi(fy)}億元（{fy:,}千元）減前三季{yi(nine)}億元（{nine:,}千元）所得第四季{yi(q4)}億元（{q4:,}千元）；法定值較原月公告加總高{yi(diff)}億元（{diff:,}千元，以法定第四季為分母{pct:.6f}%）。"
                  "2026/3/13正式年報公告後，財報金額與原月報不同，以正式財報為準進行季／年度獲利分析；月營收僅作公告時點的自結參考，原值與差異分列保留，不強制配平。差異原因未經官方直接證實，未查得另行更正原月營收的公告。"
                  f"2025年前9月月公告累計{yi(sum(allvals[:9]))}億元、全年{yi(sum(allvals))}億元。")
        require(c["text"]==expected,"DISCLOSURE_EXACT_CONTENT")
        require("p.9" in c["method"] and "p.6" in c["method"],"DISCLOSURE_PAGE")
        # Preserve original broader financial check evidence and include every disclosure source.
        all_ids=sorted(set(source_ids)|set(c["sourceIds"]))
        checks={a["id"]:a for a in evidence["checks"]}
        require(all(checks.get("source.evidence."+sid,{}).get("status")=="PASS" for sid in all_ids),"REQUIRED_SOURCE_MISSING")
        return all_ids
    except (ValueError,KeyError,TypeError,IndexError,AttributeError,ArithmeticError):
        return None

def warning_review_scope(pkg,row,check,by_id,registry):
    """Bound only the verified warning check to exact raw statement header/row.
    All full pages remain in ordinary source and financial review batches.
    """
    import unicodedata
    if check.get("status")!=STATUS:return None
    require(pkg.get("schemaVersion")=="1.1.0" and pkg["company"]["slug"]=="lk-6139" and pkg["company"]["ticker"]=="6139" and row["period"]=="2025Q4","WARNING_SCOPE_IDENTITY")
    sources={s["id"]:s for s in pkg["sources"]};claims=[c for c in pkg["claims"] if c["id"]==CLAIM];require(len(claims)==1,"WARNING_SCOPE_CLAIM")
    q={r["period"]:r for r in pkg["actuals"]}
    table={FY:(9,2,0,"114年度",q["2025FY"]["revenue"]),YTD:(6,4,2,"114年1月1日至9月30日",sum(q[f"2025Q{i}"]["revenue"] for i in (1,2,3))),"lk-2026q1":(6,2,1,"114年1月1日至3月31日",q["2025Q1"]["revenue"]),"lk-2026q2":(6,4,1,"114年4月1日至6月30日",q["2025Q2"]["revenue"]),"lk-2026q3":(6,4,1,"114年7月1日至9月30日",q["2025Q3"]["revenue"])}
    ids=set(check["sourceIds"]);require(ids==set(claims[0]["sourceIds"])|set(table) and len(ids)==len(check["sourceIds"]),"WARNING_SCOPE_COMPLETE")
    result={}
    for sid in sorted(ids):
        e=by_id[sid];src=sources[sid]
        require(src["evidenceClass"]==e["evidenceClass"]=="official" and e["fileSha256"] in src["notes"] and sha256_text(e["excerpt"])==e["citedExcerptSha256"],"WARNING_SCOPE_SOURCE_HASH")
        if sid not in table:
            require(not e.get("citedPdfPages"),"WARNING_SCOPE_NOT_PDF");result[sid]=e;continue
        # The ordinary generic source chapter may cite only EPS note pages.
        # Independently retrieve the exact physical income-statement page from
        # the same byte-pinned official original instead of guessing a page.
        from pathlib import Path
        from .hashing import sha256_bytes
        from .evidence import extract_pdf_text
        r=registry[sid];raw=Path(r["path"])
        require(r["url"]==src["url"] and r["rawSha256"]==e["fileSha256"]==sha256_bytes(raw.read_bytes()) and raw.suffix.lower()==".pdf","WARNING_SCOPE_RAW_FILE")
        page,cols,col,period,v=table[sid];parts=re.split(r"(?m)^\[Page (\d+)\]\n",extract_pdf_text(raw));pages=dict(zip(map(int,parts[1::2]),parts[2::2]));lines=pages[page].strip().splitlines()
        norm=lambda v:unicodedata.normalize("NFKC",v)
        issuer=[a for a in lines if "亞翔工程股份有限公司及子公司" in a]
        title=[a for a in lines if "合併綜合損益表" in norm(a)]
        unit=[a for a in lines if "單位：新台幣仟元" in a]
        periods=[a for a in lines if period in norm(a) and ("113" in norm(a) or "115" in norm(a))]
        rows=[a for a in lines if a.startswith("4000 營業收入 ")]
        require(all(len(a)==1 for a in (issuer,title,unit,periods,rows)),"WARNING_SCOPE_RAW_HEADER")
        require(page_amount(f"[Page {page}]\n"+pages[page],page,col,cols)==round(v*1000),"WARNING_SCOPE_RAW_AMOUNT")
        excerpt=f"Original statutory consolidated income statement, physical page {page}; exact issuer, currency unit, period columns and revenue row. Other rows reviewed in full ordinary source/financial scope.\n[Page {page}]\n"+"\n".join([*issuer,*title,*unit,*periods,*rows])
        result[sid]={**e,"excerpt":excerpt,"citedPdfPages":[page],"citedExcerptSha256":sha256_text(excerpt),"coverage":"epc_reference_warning_statutory_exact_row","completeOriginalScopeSha256":e["citedExcerptSha256"],"originalPageSha256":sha256_text(pages[page])}
    require(set(result)==ids,"WARNING_SCOPE_COVERAGE")
    return result
