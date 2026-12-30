"""Bind reader-facing R2 author claims to exact original official page/issuer row scopes.
Does not certify authored interpretation. No new model.
"""
from pathlib import Path
from html.parser import HTMLParser
import json,re,pymupdf
from .epc_review_plan import require,sha,canonical
from .epc_market_scope import verify_market_rows
class Rows(HTMLParser):
    def __init__(self):super().__init__(convert_charrefs=True);self.rows=[];self.row=None;self.cell=None
    def handle_starttag(self,tag,attrs):
        if tag=="tr":self.row=[]
        elif tag=="td" and self.row is not None:self.cell=[]
    def handle_data(self,value):
        if self.cell is not None:self.cell.append(value)
    def handle_endtag(self,tag):
        if tag=="td" and self.cell is not None:self.row.append("".join(self.cell).strip());self.cell=None
        elif tag=="tr" and self.row is not None:self.rows.append(self.row);self.row=None

def build_author_claim_scope(package,registry):
    require(package.get("schemaVersion")=="1.1.0","EPC_AUTHOR_SCHEMA_VERSION")
    sources={s["id"]:s for s in package["sources"]};ticker=package["company"]["ticker"];market={r["sourceId"]:r for r in verify_market_rows(package,registry)["rows"]};out=[]
    for claim in package["claims"]:
        if "-epc-author-" not in claim["id"]:continue
        refs=[];method=claim["method"]
        ids=claim["sourceIds"];require(ids and len(ids)==len(set(ids)),"EPC_AUTHOR_SOURCE_ROSTER")
        all_markers=re.compile("("+"|".join(re.escape(s) for s in sorted(ids,key=len,reverse=True))+")[:：]");marks=list(all_markers.finditer(method));require(set(m.group(1) for m in marks)==set(ids),"EPC_AUTHOR_DECLARED_LOCATOR_MISMATCH")
        for sid in ids:
            s=sources.get(sid);r=registry.get(sid);require(s and r and s.get("evidenceClass")=="official" and r.get("url")==s.get("url") and r["rawSha256"] in re.findall(r"(?<![a-f0-9])[a-f0-9]{64}(?![a-f0-9])",s.get("notes","")),"EPC_AUTHOR_RAW_SOURCE_BINDING")
            raw=Path(r["path"]).read_bytes();require(sha(raw)==r["rawSha256"],"EPC_AUTHOR_RAW_HASH_CHANGED")
            loc="\n".join(method[m.end():marks[i+1].start() if i+1<len(marks) else len(method)] for i,m in enumerate(marks) if m.group(1)==sid)
            if raw.startswith(b"%PDF"):
                pages=sorted(set(int(x) for x in re.findall(r"PDF\s*p\.\s*(\d+)",loc)));require(bool(pages),"EPC_AUTHOR_PDF_PAGE_REQUIRED")
                with pymupdf.open(stream=raw,filetype="pdf") as doc:
                    for page in pages:
                        require(1<=page<=len(doc),"EPC_AUTHOR_PAGE_RANGE");text=doc[page-1].get_text(sort=True);comp="\n".join(re.sub(r"[ \t]+"," ",line).strip() for line in text.splitlines() if line.strip());require(bool(comp),"EPC_AUTHOR_EMPTY_PAGE");refs.append({"sourceId":sid,"rawSha256":r["rawSha256"],"pdfPage":page,"rawPageTextHash":sha(text.encode("utf8")),"excerpt":comp})
            elif sid in market:refs.append({"sourceId":sid,"rawSha256":r["rawSha256"],"officialRow":market[sid]["row"],"tradeDate":market[sid]["tradeDate"]})
            elif "mopsov.twse.com.tw/nas/t21/" in s["url"]:
                match=re.fullmatch(r"https://mopsov\.twse\.com\.tw/nas/t21/(sii|otc)/t21sc03_(\d{3})_(\d{1,2})_0\.html",s["url"]);require(bool(match),"EPC_AUTHOR_MOPS_URL");_,roc,mo=match.groups();month=f"{int(roc)+1911}-{int(mo):02d}";require(s.get("coveredPeriods")==[month] and month in loc,"EPC_AUTHOR_MOPS_PERIOD");parser=Rows();parser.feed(raw.decode("cp950"));rows=[x for x in parser.rows if x and x[0]==ticker];require(len(rows)==1 and len(rows[0])==11,"EPC_AUTHOR_MOPS_ROW");refs.append({"sourceId":sid,"rawSha256":r["rawSha256"],"officialRow":rows[0],"month":month})
            else:
                require("monthly" in sid or "month" in sid,"EPC_AUTHOR_NONPDF_SOURCE_UNSUPPORTED");data=json.loads(raw);rows=[x for x in data if str(x.get("公司代號"))==ticker];require(len(rows)==1,"EPC_AUTHOR_MONTHLY_ROW");refs.append({"sourceId":sid,"rawSha256":r["rawSha256"],"officialRow":rows[0]})
        require(set(r["sourceId"] for r in refs)==set(ids),"EPC_AUTHOR_SCOPE_INCOMPLETE")
        out.append({"claimId":claim["id"],"claimHash":sha(canonical(claim)),"references":refs})
    result={"status":"AUTHOR_CLAIM_SOURCE_SCOPE_BOUND_NOT_INDEPENDENTLY_REVIEWED","claims":out};result["proofHash"]=sha(canonical(result));return result
