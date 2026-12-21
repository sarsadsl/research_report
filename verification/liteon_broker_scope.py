"""Private original-source validation for only the LITE-ON forecast exhibit."""
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
import hashlib,json,re

def verify(pkg,root):
    slug='liteon-2301'
    if not __debug__: raise ValueError('Run validation without Python optimisation')
    import pymupdf
    d=Path(root)/'.research-verification'/slug
    audit=json.loads((d/'broker-review-input.json').read_bytes())
    scope=json.loads((d/'broker-source-root.json').read_bytes())
    base=Path(scope['sourceRoot']).resolve(strict=True)
    assert len(audit)==len({r['sha256'] for r in audit})==5
    assert len({r['privateBrokerGroup'] for r in audit})==3
    latest={k:max(z['documentDate'] for z in audit if z['privateBrokerGroup']==k) for k in ('A','B','C')}
    grounded=[]
    for z in audit:
        rel=Path(z['file']); assert len(rel.parts)==1 and not rel.is_absolute()
        src=(base/rel).resolve(strict=True); src.relative_to(base)
        raw=src.read_bytes()
        assert hashlib.sha256(raw).hexdigest()==z['sha256'] and z['pdfPage']==1
        with pymupdf.open(stream=raw,filetype='pdf') as doc:
            assert len(doc)==z['pages'] and all(x.get_text().strip() for x in doc)
            txt=doc[0].get_text(sort=True)
            clean=lambda s:re.sub(r'\s+','',s)
            eps=[v for v in z['values'] if v is not None]
            assert all(re.search(r'(?<![\d.])'+re.escape(v)+r'(?![\d.])',txt) for v in eps)
            if z['privateBrokerGroup']=='A':
                assert re.search(r'EPS\s*\(元\).*'+r'.*'.join(map(re.escape,eps)),txt)
                assert '調整後EPS' in clean(doc[1].get_text())
            elif z['privateBrokerGroup']=='B':
                lines=txt.splitlines()
                assert all(any(re.search(rf'{year}\s*\(F\).*{re.escape(v)}\s*$',line) for line in lines) for year,v in enumerate(eps,2026))
            else:
                assert re.search(r'每股盈餘\s*\(NT\$\).*'+r'.*'.join(map(re.escape,eps)),txt)
            assert z['latestForHouse']==(z['documentDate']==latest[z['privateBrokerGroup']])
        grounded.append({'sample': z['privateBrokerGroup'], 'date':z['documentDate'],'basis':z['basis'],
                         'eps':z['values'],'pdfPage':1,'latestForHouse':z['latestForHouse'],'digest':z['sha256']})
    dsh=pkg['dashboard'];assert pkg['company']['ticker']=='2301' and dsh['forecastScenario']=='broker-reference-sensitivity'
    assert not pkg['forecasts'] and not dsh['headlineForecastYears'] and not dsh['cagrCards'] and not pkg.get('valuation')
    val=pkg['earningsQuality']['valuation'];assert val['epsBasis']=='not_applicable' and not val.get('scenarios') and val['doubleCountChecked']
    active=[r for r in grounded if r['latestForHouse'] and r['sample'] in ('B','C')]
    assert len(active)==2 and active[0]['date']!=active[1]['date']
    def r2(v):return v.quantize(Decimal('.01'),rounding=ROUND_HALF_UP)
    years=[sorted(Decimal(x['eps'][i]) for x in active) for i in (0,1)]
    med=[r2(sum(v)/2) for v in years]
    assert dsh['anonymousBrokerEps']['asOf']==max(latest.values())<=pkg['asOfDate']
    assert dsh['anonymousBrokerEps']['rows']==[dict(fiscalYear=y,group='domestic',sampleCount=2,median=float(v)) for y,v in zip((2026,2027),med)]
    assert all(t in dsh['estimateNote'] for t in ('5 份','3 家','2 份舊版','調整後 EPS','不混入','21.55','非同日或市場共識','11.88／17.40／25.70'))
    m=dsh['brokerEpsSensitivity'];lo,hi=years[1];eps=[lo,med[1],hi]
    assert m['year']==2027 and m['eps']==[float(x) for x in eps] and m['multiples']==[16,18,20]
    assert all(t in m['note'] for t in ('試算假設','不是目標價','調整後 EPS 不帶入'))
    return grounded,[[float(r2(v*k)) for k in m['multiples']] for v in eps]

def check(pkg,root,file,make):
    dash=pkg['dashboard']
    def row(key,field,st,msg,expected=None,actual=None):
        return make(check_id=key,category='pe_valuation',file_path=file,json_pointer='/dashboard/'+field,status=st,message=msg,
                    expected=expected,actual=actual,source_ids=[],node_for_hash=dash)
    if not (Path(root)/'.research-verification/liteon-2301/broker-review-input.json').exists():
        return [row('broker.liteon.private_context','brokerEpsSensitivity','NOT_VERIFIED','Local original-source verification is required.')]
    try:
        cohort,matrix=verify(pkg,root)
    except (OSError,KeyError,ValueError,TypeError,AssertionError,ArithmeticError,ImportError):
        return [row('broker.liteon.aggregate','anonymousBrokerEps','BLOCKED','Private originals, sample basis or base-case arithmetic did not reconcile.')]
    return [row('broker.liteon.aggregate','anonymousBrokerEps','PASS','Five distinct original PDFs from three brokers. Two latest conventional EPS samples; adjusted estimates excluded.'),
            *[row(f'broker.liteon.matrix.{i+1}.{j+1}','brokerEpsSensitivity','PASS','Reference-only EPS multiplication.',v,v)
              for i,rs in enumerate(matrix) for j,v in enumerate(rs)]]
