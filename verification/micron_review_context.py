"""US-only public cited-page context, preserving verified original hashes."""
from pathlib import Path
from datetime import date
import json,re
from .hashing import sha256_text
from .gemini_review import GeminiReviewError

def prepare_micron_source_scope(pkg,evidence):
    def need(ok):
        if not ok:raise GeminiReviewError('US original cited-page evidence missing or inconsistent',code='MU_PUBLIC_CITED_PAGE_EVIDENCE_INVALID')
    root=Path(__file__).resolve().parents[1]
    spec=json.loads((root/'scripts/fixtures/micron-raw-history-pins.json').read_text(encoding='utf8'))
    remarks=json.loads((root/'scripts/fixtures/micron-public-fy27q1-details.json').read_text(encoding='utf8'))['source']
    issuer=dict(id='micron-fy27q1-issuer',url='https://investors.micron.com/news/press-release/2026/Micron-Technology-Inc--Reports-Record-Results-for-the-First-Quarter-of-Fiscal-2027/default.aspx',sha256='1f811f2a246899eb6a9a7fc2d0f60391a08db22b806f681b33f73e516d43e52e')
    pins={**spec['sources'],issuer['id']:issuer,remarks['id']:remarks}
    source_by={s['id']:s for s in pkg['sources']}
    need(set(source_by)==set(pins) and len(source_by)==len(pkg['sources'])==20 and len(evidence)==20 and {e['id'] for e in evidence}==set(pins))
    wanted={sid:set() for sid in spec['sources']}
    historical={r['period']:r for r in pkg['actuals'] if r.get('period') in spec['periods']}
    need(set(historical)==set(spec['periods']) and len(pkg['actuals'])==21)
    for period,pin in spec['periods'].items():
        row=historical[period];calc=row.get('epsCalculation') or {}
        source_ids=row.get('sourceIds',[])
        required=set(pin['flowSources'])
        # These three Q4 flows are FY minus the original Q3 10-Q nine-month
        # totals. Q1 and Q2 are legitimate redundant corroboration, never a
        # substitute for the required FY, Q3 and Q4 deck evidence.
        if set(source_ids)!=required:
            need(period in ('2023Q4','2024Q4','2025Q4'))
            yy=period[2:4];extra={f'micron-fy{yy}q1-filing',f'micron-fy{yy}q2-filing'}
            need(set(source_ids)==required|extra and len(source_ids)==len(required|extra))
            # The exact same actual Q1/Q2 primary filing pages are validated
            # below against the pinned original source SHA and page locators.
            for q,sid in ((1,f'micron-fy{yy}q1-filing'),(2,f'micron-fy{yy}q2-filing')):
                corroboration=spec['periods'].get(period[:4]+f'Q{q}',{})
                need(corroboration.get('sourceId')==sid and corroboration.get('flowSources')==[sid])
            claim_id=f'mu-{period.lower()}-issuer'
            claims=[c for c in pkg.get('claims',[]) if c.get('id')==claim_id]
            method='Primary additive Q4 GAAP flows = fiscal-year 10-K amounts less the Q3 10-Q reported nine-month amounts; independently corroborated by the sum of Q1, Q2 and Q3 standalone 10-Q quarter flows. The Q4 issuer deck directly reports GAAP diluted EPS and weighted-average diluted shares.'
            need(claim_id in row.get('claimIds',[]) and len(claims)==1 and claims[0].get('evidenceClass')=='official'
                 and claims[0].get('sourceIds')==source_ids and claims[0].get('method')==method)
        for field,key in [('numerator','numeratorLocation'),('denominator','denominatorLocation')]:
            n=calc.get(field) or {};need(n.get('sourceId')==pin['sourceId'] and n.get('location')==pin[key])
            match=re.match(r'^PDF p(\d+),',n['location']);need(match is not None)
            wanted[n['sourceId']].add(int(match[1]))
    # Q4 flow proofs must include separately cited year-end and prior YTD
    # statements, which are covered by their own actual EPS statement pages.
    need(all(wanted.values()))
    selected=[]
    for e in evidence:
        sid=e['id'];s=source_by[sid];pin=pins[sid];raw=e.get('excerpt')
        need(s.get('evidenceClass')=='official' and e.get('evidenceClass')=='official' and e.get('available') is True and e.get('restricted') is False
             and s.get('url')==pin['url'] and e.get('fileSha256')==pin['sha256'] and pin['sha256'] in s.get('notes','')
             and isinstance(raw,str) and bool(raw) and sha256_text(raw)==e.get('textSha256'))
        try:need(date.fromisoformat(s['publishedDate'])<=date.fromisoformat(pkg['asOfDate']))
        except (KeyError,ValueError,TypeError):need(False)
        if sid not in wanted:
            # Current issuer HTML and prepared remarks retain their full original excerpts.
            selected.append(e);continue
        parts=re.split(r'(?m)^\[Page ([0-9]+)\]\n',raw)
        numbers=list(map(int,parts[1::2]));need(len(numbers)==len(set(numbers)))
        pages=dict(zip(numbers,parts[2::2]));need(wanted[sid]<=set(pages))
        excerpt=''.join('[Page '+str(n)+']\n'+pages[n] for n in sorted(wanted[sid]))
        need(bool(excerpt))
        selected.append({**e,'excerpt':excerpt,'citedPdfPages':sorted(wanted[sid]),'citedExcerptSha256':sha256_text(excerpt),'coverage':'original_cited_physical_pdf_pages_full_file_hash_verified'})
    return selected

def prepare_micron_issuer_dashboard_scope(source, *, review_focus):
    """Put all original issuer financial-table claims next to their exact evidence.
    
    This narrower context is used only for the dashboard. Other actual,
    source and claim review units retain the full original issuer excerpt.
    Literal ranges are authorized by the original HTML and extraction hashes.
    """
    raw=source.get("excerpt")
    if (source.get("id")!="micron-fy27q1-issuer"
        or source.get("fileSha256")!="1f811f2a246899eb6a9a7fc2d0f60391a08db22b806f681b33f73e516d43e52e"
        or source.get("textSha256")!="7c937837682df81cc0fd3791c01e60ba6c106fb1d102275860b5dcb2bd4a85aa"
        or not isinstance(raw,str) or sha256_text(raw)!=source["textSha256"]):
        raise GeminiReviewError("US issuer dashboard source pin changed",code="MU_ISSUER_DASHBOARD_EVIDENCE_INVALID")
    if review_focus not in ("segment-revenue-and-margins","non-operating-and-basis-reconciliation"):
        raise GeminiReviewError("US issuer dashboard review focus invalid",code="MU_ISSUER_DASHBOARD_EVIDENCE_INVALID")
    # Preserve the two original review slots: distinct, independently reviewed
    # source-bound views both include the complete claimed financial tables.
    ranges=[[8643,12798 if review_focus=="segment-revenue-and-margins" else 13997],[15918,24851]]
    excerpt="".join(raw[start:end] for start,end in ranges)
    if not all(anchor in excerpt for anchor in (
        "Quarterly Business Unit Financial Results","Revenue$20,909","Revenue$20,892",
        "Revenue$13,485","Revenue$8,323","Revenue$63,613","Interest income1,064",
        "Other non-operating income (expense), net1,422","55,249",
        "RECONCILIATION OF GAAP TO NON-GAAP MEASURES","(Gain) loss on equity investments, net(1,537)",
        "Estimated tax effects of above items and other tax adjustments(193)")):
        raise GeminiReviewError("US issuer dashboard exact rows missing",code="MU_ISSUER_DASHBOARD_EVIDENCE_INVALID")
    return {**source,"excerpt":excerpt,"excerptRanges":ranges,"citedExcerptSha256":sha256_text(excerpt),
            "sourceScope":"exact original HTML extraction ranges; independent review focus: "+review_focus+"; physical table 3: Quarterly Business Unit Financial Results; physical table 6: Consolidated Statements of Operations; physical table 9: Reconciliation of GAAP to Non-GAAP Measures"}

def prepare_micron_issuer_claim_scope(source, *, claim_id):
    """Supplement the exact first issuer excerpt with its cited tables 6/9."""
    if claim_id not in ("mu-2026q1-issuer","mu-2026q4-issuer","mu-2027q1-issuer"):
        raise GeminiReviewError("US issuer claim scope invalid",code="MU_ISSUER_CLAIM_EVIDENCE_INVALID")
    # Reuse byte-pinned original source verification, including exact financial
    # table anchors; not an inferred or reconstructed source.
    prepare_micron_issuer_dashboard_scope(source,review_focus="non-operating-and-basis-reconciliation")
    raw=source["excerpt"]
    ranges=[[0,13997],[15918,16768],[19793,21129]]
    excerpt="".join(raw[start:end] for start,end in ranges)
    if not all(anchor in excerpt for anchor in ("2025","Revenue$63,613$54,229$13,643",
        "Interest income1,064575139","Other non-operating income (expense), net1,422(42)(132)",
        "55,24944,2846,069","GAAP diluted earnings per share","Non-GAAP diluted earnings per share")):
        raise GeminiReviewError("US issuer claim evidence incomplete",code="MU_ISSUER_CLAIM_EVIDENCE_INVALID")
    return {**source,"excerpt":excerpt,"excerptRanges":ranges,"citedExcerptSha256":sha256_text(excerpt),
            "sourceScope":"exact original first excerpt plus physical table 6 Consolidated Statements of Operations and table 9 GAAP-to-non-GAAP; claim "+claim_id}

def prepare_micron_remarks_dashboard_scope(source, *, review_focus):
    """Co-locate every cited Prepared Remarks page in each dashboard view."""
    raw=source.get("excerpt")
    if (source.get("id")!="micron-fy27q1-remarks"
        or source.get("fileSha256")!="73dabf49c126aa2dccb37d1441842459bfb6eb35c16f2aba2e898d3da7f0c32e"
        or source.get("textSha256")!="8885a5154afb3c4d056dbae30e716d6a4a68800393c0c3c0c670f1b375c47457"
        or not isinstance(raw,str) or sha256_text(raw)!=source["textSha256"]):
        raise GeminiReviewError("US prepared remarks original pin changed",code="MU_REMARKS_DASHBOARD_EVIDENCE_INVALID")
    if review_focus not in ("product-mix-and-customer-agreements","financing-cash-deposits-capex-and-process"):
        raise GeminiReviewError("US prepared remarks review focus invalid",code="MU_REMARKS_DASHBOARD_EVIDENCE_INVALID")
    boundaries={int(m[1]):m.start() for m in re.finditer(r"(?m)^\[Page ([0-9]+)\]\n",raw)}
    if boundaries!={1:0,2:2672,3:5481,4:8684,5:11351,6:14188,7:17059,8:19197,9:21438,10:23267,11:25802}:
        raise GeminiReviewError("US prepared remarks physical page map changed",code="MU_REMARKS_DASHBOARD_EVIDENCE_INVALID")
    pages=[2,3,7,8,9,10] if review_focus=="product-mix-and-customer-agreements" else [2,7,8,9,10]
    ranges=[[boundaries[n],boundaries.get(n+1,len(raw))] for n in pages]
    excerpt="".join(raw[start:end] for start,end in ranges)
    if not all(anchor in excerpt for anchor in ("29 signed SCAs","19 reported last quarter-end","26 at the",
         "$172 billion","$41 billion","vast majority","$46.5 billion","$16.6 billion","$13.7","approximately $24 billion","$119.1 billion","$114.4 billion")):
        raise GeminiReviewError("US prepared remarks exact cited rows missing",code="MU_REMARKS_DASHBOARD_EVIDENCE_INVALID")
    return {**source,"excerpt":excerpt,"excerptRanges":ranges,"citedPdfPages":pages,
            "citedExcerptSha256":sha256_text(excerpt),
            "sourceScope":"Prepared Remarks exact physical pages; independent review focus: "+review_focus+
            "; cited product mix, SCAs, financing customer deposits, process and capex guidance. Separate issuer-release evidence reviews its own tables."}

# Isolated exact Q4-claim compaction for the historical FY24/FY25
# five-claim slot only. Full original pages are independently reviewed in
# actuals and source-directory batches. Never omit a claimed flow or EPS row.
_Q4_CORROBORATION_COMPACT_PINS = {'micron-fy24q1-filing': {'fileSha256': '93fb093cc9bd10492bf4603052d27d0cf665eea7e972763b838252e8b13dfa7d', 'citedExcerptSha256': 'be18e838b15cc36954ad1a98b656f14096a1d9309d4e19214ce217d3689671d6', 'ranges': [[0, 254], [254, 279], [311, 334], [502, 540], [761, 796]], 'compactSha256': '893987e008a40285061b6fb95e00714933496f9efe7ef254e12ba865b241261f'}, 'micron-fy24q2-filing': {'fileSha256': '12ba0039dcafe578f5632da82e8acf13fc61b5ef926ff2ca0aaee76412cff9b4', 'citedExcerptSha256': 'f81cbf873ef6b68a001ca3a8650529eda2a91a4ab5c6b271dfccb76a74c45f85', 'ranges': [[0, 289], [289, 330], [373, 412], [612, 662], [929, 980]], 'compactSha256': '0ce3db9337f9233eb1bf350a2dd713bc0a56c4d201cd7f71d70abc8777342217'}, 'micron-fy24q3-filing': {'fileSha256': 'dee4492fb708952e98adc89f05bd46db2050038779134c7a010bfda404b35172', 'citedExcerptSha256': 'da9ddcc78d1ceb14fc8fda227d8c1109df009a2484b550bc1ab5abcb92025d4b', 'ranges': [[0, 278], [278, 320], [365, 402], [600, 650], [926, 977]], 'compactSha256': '566ae421aedf84f0a723f6a2b79fdcb5ce3c484c54347c6268a14ff503d7ce57'}, 'micron-fy24q4-filing': {'fileSha256': '843455858d7ac2c00f8b15f09feefb8d44cb5f880690649fbfaa5d5864703923', 'citedExcerptSha256': '0dc7dc8648dde3db9e6f67eacec9aaf704ed2b4ff0ab23687f533bbb5e9d5a65', 'ranges': [[0, 199], [199, 235], [276, 311], [506, 551], [803, 845]], 'compactSha256': '51eb8d77b382628540cdd7323d40f9d4ef76573690a3fa011cd21f734c143f82'}, 'micron-fy24q4-deck': {'fileSha256': '4574a176ed79cbbfb2dba17342c62f04ceb6f73ec230c9a7e4c746c946471da3', 'citedExcerptSha256': 'fd15b4ebfc8e0fe63e1a42d2a4a7117cf7b177b35ffc25355b63a39fb1c675a6', 'ranges': [[0, 118], [502, 593], [593, 656], [771, 833]], 'compactSha256': '965ca7b0f904ab2334ee4895fd7bb5902a675833d25cfb6a3ecbf8f0170be9a2'}, 'micron-fy25q4-filing': {'fileSha256': '2e4ec4ad830f87a4cb4741c0d82950c44cbee927ba83fdef5460220b6be21da4', 'citedExcerptSha256': '6eef16377df8c373a74beda2cda1df914afe4c7adcf2096446b12c9a900b15aa', 'ranges': [[0, 197], [197, 235], [278, 314], [515, 561], [822, 866]], 'compactSha256': '6af6bdadac72c542d65cd95455af507407e693c07a32353c3447ffc7ebb748fd'}, 'micron-fy25q4-deck': {'fileSha256': 'f256e758ae79b31a3a123b02133c5bbb3b32eed95e827e47c3d190771748ecc2', 'citedExcerptSha256': '5ee8753b7afdf4a5e9e5222d853881b815388a5943f9e94a7f0723397ec9ac25', 'ranges': [[0, 110], [532, 625], [625, 694], [816, 866]], 'compactSha256': '5ba3970a28ab172a428632f9f3622749d15e45a2df030ffc4aedee79511433de'}}

def compact_micron_q4_claim_group(unit):
    claims=unit.get('packageSlice',{}).get('claims',[])
    if [c.get('id') for c in claims]!=['mu-2024q4-issuer','mu-2025q1-issuer','mu-2025q2-issuer','mu-2025q3-issuer','mu-2025q4-issuer']:
        return None
    if unit.get('scope',{}).get('collections')!=['claims'] or unit.get('reportSections'):
        return None
    for claim in (claims[0],claims[-1]):
        if 'independently corroborated by the sum of Q1, Q2 and Q3 standalone 10-Q quarter flows' not in claim.get('method',''):
            return None
    direct={sid for c in claims[1:-1] for sid in c.get('sourceIds',[])}
    output=[];found=set()
    for source in unit.get('sourceEvidence',[]):
        sid=source.get('id');pin=_Q4_CORROBORATION_COMPACT_PINS.get(sid)
        if pin is None:
            output.append(source);continue
        # The direct FY25 Q1/Q2/Q3 claims still receive complete original pages.
        if sid in direct or source.get('excerptRange') is not None:raise GeminiReviewError('Q4 compact scope mismatch',code='MU_Q4_COMPACT_SCOPE_INVALID')
        raw=source.get('excerpt')
        if (not isinstance(raw,str) or source.get('fileSha256')!=pin['fileSha256']
                or source.get('citedExcerptSha256')!=pin['citedExcerptSha256'] or sha256_text(raw)!=pin['citedExcerptSha256']):
            raise GeminiReviewError('Q4 compact original page pin mismatch',code='MU_Q4_COMPACT_EVIDENCE_INVALID')
        excerpt=''.join(raw[a:b] for a,b in pin['ranges'])
        if sha256_text(excerpt)!=pin['compactSha256']:raise GeminiReviewError('Q4 compact row evidence mismatch',code='MU_Q4_COMPACT_EVIDENCE_INVALID')
        output.append({**source,'excerpt':excerpt,'citedExcerptSha256':pin['compactSha256'],
                       'excerptRanges':pin['ranges'],'originalCitedExcerptSha256':pin['citedExcerptSha256'],
                       'sourceScope':'Exact physical cited-page row ranges: period/units and GAAP flow rows or direct Q4 diluted EPS/shares. Full original page separately reviewed.'})
        found.add(sid)
    if found!=set(_Q4_CORROBORATION_COMPACT_PINS):return None
    return {**unit,'sourceEvidence':output}
