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
        need(set(row.get('sourceIds',[]))==set(pin['flowSources']))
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
