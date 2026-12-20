"""Cited public statement pages for this exact EMC report, never private originals."""
import json
import re
from .gemini_review import GeminiReviewError
from .hashing import sha256_text

_EMC_HTML = 'c72423dc337a50a13391f25c99aa326995858bd51ed4285e9340e5a1c6dd5ec9'
_EMC_CHAPTER_REPAIR_HTML = '2cd39fbaf2ef7c0884d8c175ac16f4726e9a56a0730ca49b853a48924625eb98'
_EMC_CITATIONS = {'emc-2026q1': ('b301ce8515342d6c57bb1ba0b14603df69827188c2e149c47f477f8fec3559b3', (5, 25, 26)), 'emc-2025q4': ('631ba5e313a24a7787989ccda089f8638364b2d2e1e85afb0385644a5ef795f8', (8, 46, 47)), 'emc-2024q4': ('27fbfc3e587a473ddd6dd8a11bc2bbd871f73eeeff3eba825b90dcc49af25cea', (8, 48)), 'emc-2023q4': ('caa09236e7b3ce5b09e4fcf4153389db064a8e6e821ce32c0b5eb5e1c1975512', (8, 42, 43)), 'emc-2026q2': ('245b41f9f54c9542ffac64141d546fde0f28d0537d9f36307028b081318e0f20', (5, 25, 26)), 'emc-2026q3': ('e96af666cc214d4ab2d54d101b65bf006cc56aaef8b720d1e4ed16c3457d4cd4', (5, 25, 26)), 'official-monthly-twse': ('2b189d647b7f4b910a83b171246efbfb5f93e6c4007092a5eeddeaf43a70a219', ())}

def prepare_emc_citations(context):
    def invalid():
        return GeminiReviewError("Exact EMC public evidence missing or changed", code="PUBLIC_PAGE_EVIDENCE_INVALID")
    package=context["package"]
    if package["company"].get("ticker")!="2383" or context.get("fullReport",{}).get("sha256") not in {_EMC_HTML, _EMC_CHAPTER_REPAIR_HTML}:
        raise invalid()
    sources=context["sourceEvidence"]
    if len(sources)!=len(_EMC_CITATIONS) or {s.get("id") for s in sources}!=set(_EMC_CITATIONS):
        raise invalid()
    scoped=[]
    for source in sources:
        sid=source["id"]
        digest, nums = _EMC_CITATIONS[sid]
        raw=source.get("excerpt")
        if (source.get("restricted") is not False or source.get("available") is not True or
            source.get("evidenceClass")!="official" or source.get("fileSha256")!=digest or
            not isinstance(raw,str) or not raw.strip() or sha256_text(raw)!=source.get("textSha256")):
            raise invalid()
        if not nums:
            try:
                matches=[r for r in json.loads(raw) if str(r.get("\u516c\u53f8\u4ee3\u865f"))=="2383"]
            except (ValueError, TypeError, AttributeError):
                raise invalid()
            if len(matches)!=1:
                raise invalid()
            excerpt="Exact issuer row from official exchange snapshot:\n"+json.dumps(matches[0],ensure_ascii=False)
        else:
            parts=re.split(r"(?m)^\[Page ([0-9]+)\]\n",raw)
            idx=[int(x) for x in parts[1::2]]
            bodies=dict(zip(idx,parts[2::2]))
            if not idx or idx!=list(range(1,len(idx)+1)) or any(not bodies.get(n,"").strip() for n in nums):
                raise invalid()
            excerpt="Cited original PDF pages; do not infer beyond them.\n"+"\n".join(
                f"[Page {n}]\n"+bodies[n].strip() for n in nums)
        scoped.append({**source,"excerpt":excerpt,"citedPdfPages":list(nums),
                       "citedExcerptSha256":sha256_text(excerpt),"coverage":"cited_official_pages_or_exchange_row"})
    return {**context,"sourceEvidence":scoped,"_privateReferenceReviewBound":True,
            "_mandatoryCollectionEvidence":{"dashboard":["official-monthly-twse","emc-2026q3"],
                "report":["official-monthly-twse","emc-2026q3"],"thesis":["official-monthly-twse","emc-2026q3"]}}
