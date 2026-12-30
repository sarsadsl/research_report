"""Narrow v1.1 reconciliation scopes: retain exact official issuer columns and row.
Full original pages remain bound in ordinary source/financial/claim review.
"""
import re
from .hashing import sha256_text

PROFILES={("uis-2404","2404"):("\u6f22\u5510\u96c6\u6210",9,True),("acter-5536","5536"):("\u8056\u6689\u5de5\u7a0b\u79d1\u6280",8,False)}

def narrow_revenue_statement(e, issuer, annual_page, labeled, year):
    # No arbitrary truncation: each original header and the complete net-revenue
    # line in the precise statutory income-statement page, plus row label and
    # adjacent cost heading, are preserved. Other cited pages maintain their
    # full ordinary source scope separately.
    if sha256_text(e['excerpt'])!=e.get('citedExcerptSha256'):raise ValueError('EPC_RECONCILIATION_ORIGINAL_SCOPE_HASH')
    pp=re.split(r'(?m)^\[Page ([0-9]+)\]\n',e['excerpt'])
    pages=dict(zip(map(int,pp[1::2]),pp[2::2]))
    found=[]
    for n in (6,annual_page):
        if n not in pages:continue
        ls=pages[n].strip().splitlines()
        if len(ls)<10 or issuer not in ls[0] or "\u5408\u4f75\u7d9c\u5408\u640d\u76ca\u8868" not in ls[1] or "\u65b0\u53f0\u5e63\u5343\u5143" not in ''.join(ls[:6]):continue
        header=ls[4].split()
        if len(header) not in (2,4) or not any(h.startswith(f"{year-1911}\u5e74") for h in header):continue
        if labeled:
            matches=[i for i,l in enumerate(ls) if l.strip().startswith("\u71df\u696d\u6536\u5165\u6de8\u984d")]
        else:
            matches=[i-1 for i,l in enumerate(ls) if l.strip()=="\u71df\u696d\u6210\u672c"]
        if len(matches)!=1 or matches[0]<7:continue
        idx=matches[0];tokens=ls[idx].strip().replace('$','').split()
        cells=tokens[1:] if labeled else tokens
        if len(cells)!=2*len(header) or not all(re.fullmatch(r'\d[\d,]*',v) for v in cells):continue
        # Preserve raw row and exact period column positions.
        vals={h:int(cells[j*2].replace(',','')) for j,h in enumerate(header)}
        excerpt=(f"Original consolidated statutory revenue row; physical page {n}, TWD thousands:\n[Page {n}]\n"+'\n'.join(ls[:6])+"\n[Other original rows omitted; full original source reviewed separately]\n"+ls[idx]+"\n"+ls[idx+1])
        found.append((n,excerpt,vals,sha256_text(pages[n])))
    if len(found)!=1:raise ValueError("EPC_RECONCILIATION_INCOME_STATEMENT_SCOPE")
    n,excerpt,vals,pagehash=found[0]
    return {**e,"excerpt":excerpt,"citedPdfPages":[n],"citedExcerptSha256":sha256_text(excerpt),"coverage":"epc_statutory_revenue_exact_header_and_row","completeOriginalScopeSha256":e["citedExcerptSha256"],"originalPageSha256":pagehash,"periodRevenueTwdThousands":vals}

def quarter_scope(pkg,row,check,by_id):
    profile=PROFILES.get((pkg["company"]["slug"],pkg["company"]["ticker"]))
    if not profile:return None
    if row["period"]!=f'{row["fiscalYear"]}Q{row["quarter"]}' or row["currency"]!="TWD" or row["scale"]!="million":raise ValueError("EPC_RECONCILIATION_BASIS")
    ids=set(check["sourceIds"]);sources={s["id"]:s for s in pkg["sources"]};result={}
    expected_ids=set(row["sourceIds"]);fy=row["fiscalYear"];q=row["quarter"]
    months=[m for m in pkg["monthlyRevenue"] if m["year"]==fy and (q-1)*3+1<=m["month"]<=q*3]
    if len(months)!=3 or len({m["month"] for m in months})!=3 or any(m["currency"]!="TWD" or m["scale"]!="thousand" or m["evidenceClass"]!="official" for m in months):raise ValueError("EPC_RECONCILIATION_MONTHLY_SCOPE")
    for m in months:expected_ids.update(m["sourceIds"])
    if q==4 and row["evidenceClass"]=="research_inference":
        parents=[r for r in pkg["actuals"] if r["period"] in {f"{fy}FY",f"{fy}Q1",f"{fy}Q2",f"{fy}Q3"}]
        if len(parents)!=4:raise ValueError("EPC_RECONCILIATION_PARENT_SCOPE")
        for r in parents:expected_ids.update(r["sourceIds"])
    if ids!=expected_ids or len(ids)!=len(check["sourceIds"]) or abs(check["actual"]-row["revenue"])>1e-6 or abs(check["expected"]-sum(m["revenue"] for m in months)/1000)>1e-6:raise ValueError("EPC_RECONCILIATION_CHECK_SCOPE")
    for sid in sorted(ids):
        e=by_id[sid];src=sources[sid]
        if src["evidenceClass"]!="official" or e["evidenceClass"]!="official" or e["fileSha256"] not in src["notes"]:raise ValueError("EPC_RECONCILIATION_SOURCE_IDENTITY")
        if not e.get("citedPdfPages"):
            # Monthly and issuer-announcement rows were independently extracted
            # before this step; preserve these exact bounded original excerpts.
            result[sid]=e
        else:result[sid]=narrow_revenue_statement(e,*profile,row["fiscalYear"])
    year=row["fiscalYear"];quarter=row["quarter"];roc=year-1911
    def header(period):
        return f"{roc}\u5e74\u5ea6" if period.endswith("FY") else f"{roc}\u5e74{(int(period[-1])-1)*3+1}\u6708\u81f3{int(period[-1])*3}\u6708"
    originals={sid:e["periodRevenueTwdThousands"] for sid,e in result.items() if "periodRevenueTwdThousands" in e}
    rows=[r for r in pkg["actuals"] if r["fiscalYear"]==year and (r["period"].endswith("FY") or r.get("quarter") in (1,2,3))]
    # Each direct financial row used by the reconciliation must agree with its
    # exact original period column. No validation based on coincidental amount.
    matched=set()
    for r in rows if quarter==4 else [row]:
        sids=set(r["sourceIds"]) & set(originals)
        if not sids:continue
        for sid in sids:
            h=header(r["period"]);vals=originals[sid]
            if vals.get(h)!=round(r["revenue"]*1000):raise ValueError("EPC_RECONCILIATION_RAW_PERIOD_AMOUNT")
            matched.add(sid)
    if quarter==4:
        # The true FY-minus-9M derivation must be visible in the raw FY/YTD
        # columns, in addition to all direct quarterly component rows.
        fy_header=header(str(year)+"FY");ytd_header=f"{roc}\u5e741\u6708\u81f39\u6708"
        fy=[v[fy_header] for v in originals.values() if fy_header in v]
        ytd=[v[ytd_header] for v in originals.values() if ytd_header in v]
        if not fy or not ytd or len(set(fy))!=1 or len(set(ytd))!=1 or fy[0]-ytd[0]!=round(row["revenue"]*1000):raise ValueError("EPC_RECONCILIATION_RAW_FY_MINUS_9M")
        matched.update(sid for sid,v in originals.items() if ytd_header in v or fy_header in v)
    if matched!=set(originals):raise ValueError("EPC_RECONCILIATION_UNBOUND_STATUTORY_SOURCE")
    if set(result)!=ids:raise ValueError("EPC_RECONCILIATION_SOURCE_COVERAGE")
    return result
