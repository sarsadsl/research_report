"""Bind exact rendered Kinsus EQ section evidence to source-only formal review partitions."""
from html.parser import HTMLParser
import re
from .gemini_review import GeminiReviewError

FIELDS = ("period","periodType","currency","scale","revenue","operatingIncome","nonOperatingNet","pretaxIncome","incomeTax","netIncomeAttributable","reportedEps","normalizedEps","weightedAverageShares")

def need(ok):
    if not ok:
        raise GeminiReviewError("Kinsus EQ section evidence binding incomplete",code="BATCH_COVERAGE_INCOMPLETE")

class ReaderPages(HTMLParser):
    def __init__(self, raw):
        super().__init__(convert_charrefs=True)
        self.page=None;self.depth=0;self.pages={};self.items={};self.item=None
        self.feed(raw);self.close()
    @staticmethod
    def text(parts):
        return " ".join(" ".join(parts).split())
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=="section":
            if self.page is not None:self.depth+=1
            elif "page" in a.get("class","").split() and a.get("data-page") in {"5","6","11"}:
                self.page=a["data-page"];need(self.page not in self.pages)
                self.pages[self.page]=[];self.items[self.page]=[];self.depth=1
        if self.page is not None and tag in {"tr","li"}:
            need(self.item is None)
            self.item=(tag,[])
    def handle_data(self,data):
        if self.page is not None:
            self.pages[self.page].append(data)
            if self.item is not None:self.item[1].append(data)
    def handle_endtag(self,tag):
        if self.page is None:return
        if self.item is not None and tag==self.item[0]:
            self.items[self.page].append((tag,self.text(self.item[1])))
            self.item=None
        if tag=="section":
            self.depth-=1
            if not self.depth:self.page=None

def bind_formal_eq_section(payload,pkg,html):
    need(isinstance(html,str) and bool(html) and not payload.get("packageSlice"))
    scope=payload["batch"]["scope"]
    refs=scope["sectionIds"]
    need(len(refs)==1 and refs[0] in {"section-3","kinsus-3189-section-3"})
    authored=[x for x in pkg["sections"] if x.get("id")==refs[0]]
    need(len(authored)==1 and authored[0].get("type")=="bridge" and authored[0].get("payloadRefs")==["earningsQuality","claims"])
    sections=payload["reportSections"]
    need(len(sections)==1 and sections[0].get("id")==refs[0] and sections[0].get("payloadRefs")==["earningsQuality","claims"])
    ids=set(scope["sourceIds"]);ev=payload["sourceEvidence"];actual={x.get("id") for x in ev}
    need(ids and ids==actual and len(ev)==len(ids))
    source_records={x["id"]:x for x in pkg["sources"]};need(ids<=set(source_records))
    claim_indices={x["id"]:i for i,x in enumerate(pkg["claims"])};need(len(claim_indices)==len(pkg["claims"]))
    rows=[];periods=set()
    for i,r in enumerate(pkg["earningsQuality"]["periods"]):
        if ids.intersection(r["sourceIds"]):
            need(all(x in source_records for x in r["sourceIds"]) and all(x in claim_indices for x in r["claimIds"]))
            rows.append([i,*[r.get(k) for k in FIELDS],r["sourceIds"],[claim_indices[x] for x in r["claimIds"]]])
            periods.add(r["period"])
    if not rows:
        need(all(re.fullmatch(r"kinsus-3189-official-month-history-twse-20\d\d-\d\d",sid) or sid=="kinsus-3189-official-monthly-twse" for sid in ids))
    reader=ReaderPages(html);need(set(reader.pages)=={"5","6","11"} and all(reader.pages.values()))
    page6=reader.text(reader.pages["6"]);need("EARNINGS QUALITY" in page6 and "7950" in page6)
    page5=[text for tag,text in reader.items["5"] if tag=="tr" and (text.split(" ",1)[0] in periods or text.split(" ",1)[0] in {p[:4] for p in periods})]
    page11=[text for tag,text in reader.items["11"] if tag=="li" and text.split(" ",1)[0] in periods]
    out=dict(payload);out["reportSections"]=[{**sections[0],"sourceIds":scope["sourceIds"]}]
    out["sectionCanonicalEarningsRows"]={"columns":["canonicalIndex",*FIELDS,"sourceIds","linkedClaimCanonicalIndices"],"rows":rows,"renderedPage6":page6,"renderedPage5Rows":page5,"renderedPage11Rows":page11,"scopeNote":"Review exact rendered page 6 and supplied canonical EQ rows against the cited original source partition; page 5/11 excerpts are actual matching displayed period rows. Linked claim indices identify separately complete claim review scopes, not a substitute for missing raw evidence." if rows else "This is a source-list/metadata partition; monthly sources do not establish statutory EQ or EPS. Monthly figures and claims remain independently covered in their own complete source/data scopes. Verify only actual source metadata association and rendered limitations."}
    return out
