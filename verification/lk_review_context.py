"""Public original cited pages and local broker receipt for LK 6139."""
import json,re,unicodedata
from .gemini_review import GeminiReviewError
from .hashing import sha256_text
from .lk_broker_scope import verify

PAGES= {'lk-2023fy-consolidated': [9, 55], 'lk-2024fy-consolidated': [9, 58], 'lk-2025fy': [9, 53, 54, 58], 'lk-2025q3': [6, 43, 44], 'lk-2026q1': [6, 38, 39, 40], 'lk-2026q2': [6, 38, 39, 41, 42], 'lk-2026q3': [3, 6, 42, 43], 'official-monthly-twse': [], 'lk-investor-20260723': [5, 12, 13, 14]}
TAX_PAGES= {'lk-2023fy-consolidated': [9], 'lk-2024fy-consolidated': [9], 'lk-2025fy': [9, 53, 54], 'lk-2025q3': [6], 'lk-2026q1': [6, 38, 39], 'lk-2026q2': [6, 38, 39], 'lk-2026q3': [6], 'official-monthly-twse': []}

def prepare_lk_citations(context,root):
    p=context["package"]
    def fail():return GeminiReviewError("Cited LK evidence missing or changed",code="PUBLIC_PAGE_EVIDENCE_INVALID")
    if (p["company"]["slug"],p["company"]["ticker"])!=("lk-6139","6139"):raise fail()
    srcs={x["id"]:x for x in p["sources"]}
    evidence=context["sourceEvidence"]
    if set(srcs)!=set(PAGES) or {x["id"] for x in evidence}!=set(PAGES) or len(evidence)!=len(PAGES):raise fail()
    selected=[]; tax={}
    def compact(text):return "\n".join(re.sub(r"[ \t]+"," ",line).strip() for line in text.splitlines() if line.strip())
    for x in evidence:
        k=x["id"]; raw=x.get("excerpt"); digest=x.get("fileSha256")
        if (x.get("restricted") is not False or x.get("available") is not True or x.get("evidenceClass")!="official" or
            not isinstance(raw,str) or not raw or sha256_text(raw)!=x.get("textSha256") or not isinstance(digest,str) or digest not in srcs[k].get("notes","")):raise fail()
        if k=="official-monthly-twse":
            match=[r for r in json.loads(raw) if str(r.get("公司代號"))=="6139"]
            if len(match)!=1:raise fail()
            excerpt="Official exchange issuer row:\n"+json.dumps(match[0],ensure_ascii=False)
        else:
            parts=re.split(r"(?m)^\[Page ([0-9]+)\]\n",raw); idx=list(map(int,parts[1::2]));pages=dict(zip(idx,parts[2::2]))
            if not idx or idx!=list(range(1,len(idx)+1)) or any(not pages.get(i,"").strip() for i in PAGES[k]):raise fail()
            excerpt="Original cited PDF pages (physical):\n"+'\n\n'.join(f"[Page {i}]\n{compact(pages[i])}" for i in PAGES[k])
            if TAX_PAGES.get(k):
                pieces=[]
                for i in TAX_PAGES[k]:
                    lines=compact(pages[i]).splitlines()
                    # Preserve original labels, period header and values; normalize horizontal whitespace only.
                    if i in (53,54,38,39):
                        selected_lines=lines
                        if i in (53,38):
                            start=next((j for j,l in enumerate(lines) if "29.營業外收入及支出" in unicodedata.normalize("NFKC",l).replace(" ","")),None)
                            if start is not None:selected_lines=[lines[0],*lines[start:]]
                        elif i==39 and k=="lk-2026q1":
                            stop=next((j for j,l in enumerate(lines) if "30.所得稅" in unicodedata.normalize("NFKC",l).replace(" ","")),None)
                            if stop is not None:selected_lines=lines[:stop]
                    else:
                        # Statement header includes issuer, consolidated basis, units and each comparison period.
                        selected_lines=lines[:7]+[l for l in lines[7:] if re.match(r"^(?:4000|5900|6900|7000|7010|7020|7050|7100|7900|7950|8200|8610|8620)\b",l)]
                        if len(selected_lines)<=7:selected_lines=lines
                    pieces.append(f"[Page {i}] original cited rows (horizontal whitespace normalized)\n"+"\n".join(selected_lines))
                t='\n\n'.join(pieces)
                tax[k]={**x,"excerpt":t,"citedPdfPages":TAX_PAGES[k],"citedExcerptSha256":sha256_text(t),"coverage":"original_statement_and_cited_l2_notes"}
        selected.append({**x,"excerpt":excerpt,"citedPdfPages":PAGES[k],"citedExcerptSha256":sha256_text(excerpt),"coverage":"cited_official_pages"})
    try:verify(p,root)
    except (OSError,KeyError,ValueError,TypeError,AssertionError,ArithmeticError,ImportError):raise fail() from None
    return {**context,"sourceEvidence":selected,"_privateReferenceReviewBound":True,
      "_isolatedL2Evidence":tax, "_mandatoryCollectionEvidence":{"dashboard":["official-monthly-twse","lk-2026q3"],"report":["official-monthly-twse","lk-2026q3"],"thesis":["lk-2026q3","lk-investor-20260723"]}}
