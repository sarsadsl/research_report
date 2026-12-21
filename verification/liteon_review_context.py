"""Scope independent review to cited, hash-pinned source pages."""
import json,re
from .gemini_review import GeminiReviewError
from .hashing import sha256_text
from .liteon_broker_scope import verify

def prepare_liteon_citations(context,root):
    p=context["package"]
    def fail():return GeminiReviewError("Cited LITE-ON evidence missing or changed",code="PUBLIC_PAGE_EVIDENCE_INVALID")
    if (p["company"]["slug"],p["company"]["ticker"])!=("liteon-2301","2301"):raise fail()
    n={"liteon-2023fy":(9,10,67),"liteon-2024fy":(9,10,69,70),"liteon-2025fy":(9,10,67),
       "liteon-2025q3":(6,43),"liteon-2026q1":(6,42),"liteon-2026q2":(6,44,45),
       "liteon-2026q3":(6,9,10,43,46),"official-monthly-twse":()}
    srcs={r["id"]:r for r in p["sources"]}
    evidence=context["sourceEvidence"]
    if set(srcs)!=set(n) or {r["id"] for r in evidence}!=set(n) or len(evidence)!=len(n):raise fail()
    selected=[]; tax_evidence={}
    for r in evidence:
        key=r["id"];raw=r.get("excerpt");digest=r.get("fileSha256")
        if (r.get("restricted") is not False or r.get("available") is not True or r.get("evidenceClass")!="official"
            or not isinstance(raw,str) or not raw or sha256_text(raw)!=r.get("textSha256")
            or not isinstance(digest,str) or len(digest)!=64 or digest not in srcs[key].get("notes","")):raise fail()
        if not n[key]:
            matching=[x for x in json.loads(raw) if str(x.get("公司代號"))=="2301"]
            if len(matching)!=1:raise fail()
            excerpt="Official exchange issuer row:\n"+json.dumps(matching[0],ensure_ascii=False)
        else:
            parts=re.split(r"(?m)^\[Page ([0-9]+)\]\n",raw)
            idx=list(map(int,parts[1::2])); pages=dict(zip(idx,parts[2::2]))
            if not idx or idx!=list(range(1,len(idx)+1)) or any(not pages.get(i,"").strip() for i in n[key]):raise fail()
            excerpt="Original cited PDF pages (physical page numbers):\n"+'\n\n'.join(
                        f"[Page {i}]\n{pages[i].strip()}" for i in n[key])
        if n[key]:
            # Retain the exact original column headers, unit declaration, and lines
            # around the three consolidated tax-bridge rows. No edited amounts.
            tax_pages=[i for i in n[key] if i<=10 and i not in (9,10) or i in (9,10) and key.endswith("fy")]
            tax_windows=[]
            for i in tax_pages:
                lines=[line.strip() for line in pages[i].splitlines() if line.strip()]
                included=set(range(min(9,len(lines))))
                for j,line in enumerate(lines):
                    if re.match(r"^\s*(?:7900|7950|8200)\s",line):
                        included.update(range(j,min(j+4,len(lines))))
                if len(included)>9:
                    tax_windows.append(f"[Page {i}] exact title/columns and statutory tax bridge rows (unrelated rows omitted)\n"+
                        '\n'.join(lines[j] for j in sorted(included)))
            if not tax_windows:raise fail()
            tax_text='\n\n'.join(tax_windows)
            # Attach only the original statement and item-note passages needed
            # by L2. Other page material (cash flow, EPS, OCI) stays in the
            # independently reviewed official-source and financial-row batches.
            cited_tax_pages=[i for i in tax_pages if f"[Page {i}]" in tax_text]
            if key=="liteon-2026q3":
                statement=pages[6]
                start=re.search(r"(?m)^6900\s",statement)
                stop=re.search(r"(?m)^\s*8310\s",statement)
                notes=pages[43]
                depreciation=re.search(r"(?m)^\s*\(三\s*\)",notes)
                if not start or not stop or not depreciation or start.start()>=stop.start():raise fail()
                header=statement.splitlines()[:9]
                bridge=statement[start.start():stop.start()]
                if not all(re.search(r"(?m)^"+code+r"\s",bridge) for code in ("6900","7020","7000","7900","7950","8200")):raise fail()
                details=notes[:depreciation.start()].strip()
                if not all(value in details for value in ("1,374,054","751,079","15,357","646,952")):raise fail()
                tax_text="[Page 6] Original title, period columns and operating-to-consolidated-profit bridge:\n"+'\n'.join(
                    line.strip() for line in header if line.strip())+'\n'+'\n'.join(
                    line.strip() for line in bridge.splitlines() if line.strip())+(
                    "\n\n[Page 43] Original other gains/losses and finance-cost notes:\n"+details)
                cited_tax_pages=[6,43]
            tax_evidence[key]={**r,"excerpt":tax_text,"citedPdfPages":cited_tax_pages,
                "citedExcerptSha256":sha256_text(tax_text),"coverage":"original_statutory_tax_bridge_rows_and_cited_l2_notes"}
        selected.append({**r,"excerpt":excerpt,"citedPdfPages":list(n[key]),"citedExcerptSha256":sha256_text(excerpt),
                         "coverage":"cited_official_pages"})
    try: verify(p,root)
    except (OSError,KeyError,ValueError,TypeError,AssertionError,ArithmeticError,ImportError):raise fail() from None
    actuals=p.get("actuals",[])
    annual=[x for x in actuals if x.get("period")=="2025FY"]
    if len(annual)!=1 or not {"liteon-2025fy"}.issubset(annual[0].get("sourceIds",[])):raise fail()
    yr=annual[0]
    roster={"canonicalActualPeriods":[r["period"] for r in actuals],
            "annual2025":{"pointer":f"/actuals/{actuals.index(yr)}","source":"liteon-2025fy PDF 9–10, 67",
              **{k:yr[k] for k in ("period","revenue","operatingIncome","netIncome","eps")}},
            "taxBridgeScope":"The L2 batch includes the referenced statement rows from all seven original public filings. Full individual financial rows remain separately reviewed. Consolidated profit is not parent-attributable profit."}
    return {**context,"sourceEvidence":selected,"_privateReferenceReviewBound":True,
            "_liteonCanonicalCoverage":roster,"_isolatedL2Evidence":tax_evidence,
            "_mandatoryCollectionEvidence":{k:["official-monthly-twse","liteon-2026q3"] for k in ("dashboard","report","thesis")}}
