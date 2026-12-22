"""Bound the public review context to original cited issuer pages; no broker text transmitted."""
import json,re
from .gemini_review import GeminiReviewError
from .hashing import sha256_text
from .broker_study import recompute_study


def prepare_generic_citations(context,root):
    p=context['package'];slug=p['company']['slug'];srcs={s['id']:s for s in p['sources']}
    def fail():return GeminiReviewError('Source-bound generic public evidence missing or changed',code='PUBLIC_PAGE_EVIDENCE_INVALID')
    def compact(text):return '\n'.join(re.sub(r'[ \t]+',' ',x).strip() for x in text.splitlines() if x.strip())
    evidence=context['sourceEvidence'];selected=[]
    if len(evidence)!=len(srcs) or {e['id'] for e in evidence}!=set(srcs):raise fail()
    try:recompute_study(root,p)
    except (OSError,KeyError,ValueError,TypeError,ArithmeticError,ImportError):raise fail() from None
    for e in evidence:
        sid=e['id'];raw=e.get('excerpt');digest=e.get('fileSha256')
        if e.get('restricted') is not False or e.get('available') is not True or e.get('evidenceClass')!='official' or not isinstance(raw,str) or not raw or sha256_text(raw)!=e.get('textSha256') or not isinstance(digest,str) or digest not in srcs[sid].get('notes',''):raise fail()
        if sid.endswith('official-monthly-twse') or sid.endswith('official-monthly-tpex'):
            try: rows=[x for x in json.loads(raw) if str(x.get('公司代號'))==p['company']['ticker']]
            except (ValueError,TypeError,AttributeError):raise fail() from None
            if len(rows)!=1:raise fail()
            excerpt='Official exchange issuer row:\n'+json.dumps(rows[0],ensure_ascii=False);pages=[]
        else:
            parts=re.split(r'(?m)^\[Page ([0-9]+)\]\n',raw);idx=list(map(int,parts[1::2]));by_page=dict(zip(idx,parts[2::2]));
            if not idx or idx!=list(range(1,len(idx)+1)):raise fail()
            cited={int(n) for c in p['claims'] if sid in c.get('sourceIds',[]) for n in re.findall(r'(?i)\bp\.\s*(\d+)',c.get('method',''))}
            # A multi-source claim may cite a page only in one filing; retain all cited pages that exist, never invent a page.
            pages=sorted(n for n in cited if n in by_page and by_page[n].strip());
            if not pages:raise fail()
            excerpt='Original cited PDF pages (physical):\n'+'\n\n'.join(f'[Page {n}]\n{compact(by_page[n])}' for n in pages)
        selected.append({**e,'excerpt':excerpt,'citedPdfPages':pages,'citedExcerptSha256':sha256_text(excerpt),'coverage':'cited_official_pages'})
    return {**context,'sourceEvidence':selected,'_privateReferenceReviewBound':True}
