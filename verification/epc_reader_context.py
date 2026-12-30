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
