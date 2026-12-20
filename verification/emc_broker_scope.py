"""Validate only EMC's explicitly scoped private broker exhibit."""
import hashlib,json,re
from pathlib import Path
from decimal import Decimal as D, ROUND_HALF_UP
from statistics import median
def check(pkg,root,file,make):
    dash=pkg['dashboard']; ptr='/dashboard/'
    def row(key,cat,field,st,msg,expected=None,actual=None):
        return make(check_id=key,category=cat,file_path=file,json_pointer=ptr+field,status=st,message=msg,expected=expected,actual=actual,source_ids=[],node_for_hash=dash)
    def q(x): return x.quantize(D('.01'),rounding=ROUND_HALF_UP)
    try:
        assert (pkg['company']['ticker'],pkg['company']['slug'],dash['forecastScenario'])==('2383','emc-2383','broker-reference-sensitivity')
        assert not pkg['forecasts'] and not dash['cagrCards'] and not dash['headlineForecastYears'] and not dash.get('valuation') and not pkg.get('valuation')
        val=pkg['earningsQuality']['valuation'];assert val['epsBasis']=='not_applicable' and not val.get('scenarios') and val['doubleCountChecked']
        scope = Path(root)/'.research-verification/emc-2383'
        original_file=scope/'private-broker-originals.json'
        proof_file=scope/'private-broker-evidence.json'
        if not original_file.exists() and not proof_file.exists():
            return [row('broker.emc.private_context','pe_valuation','brokerEpsSensitivity','NOT_VERIFIED','Local original-source verification is required.')]
        if not __debug__:
            raise ValueError('Run source validation without Python optimisation')
        import pymupdf
        manifest=json.loads(original_file.read_bytes())
        source_root=Path(manifest['sourceRoot']).resolve(strict=True)
        originals=manifest['originals']
        proof=json.loads(proof_file.read_bytes())
        rows=proof['rows'];assert len(rows)==len({x['id'] for x in rows})==len({x['sha256'] for x in rows})==len(originals)==6
        for x in rows:
            o=originals[x['id']]
            rel=Path(o['relativePath'])
            assert not rel.is_absolute() and '..' not in rel.parts
            p=(source_root/rel).resolve(strict=True)
            p.relative_to(source_root)
            raw=p.read_bytes();assert hashlib.sha256(raw).hexdigest()==x['sha256']==o['rawSha256']
            with pymupdf.open(stream=raw,filetype='pdf') as pdf:
                i=x['pdfPage']; assert type(i) is int and 1<=i<=len(pdf)
                text=pdf[i-1].get_text()
                assert hashlib.sha256(text.encode()).hexdigest()==x['pageTextSha256']
                for year,num in (x.get('eps') or {}).items():
                    n=f'{D(str(num)):,.2f}'.rstrip('0').rstrip('.')
                    assert year in ('2026','2027','2028') and D(str(num))>0 and re.search(r'(?<![\d.])'+re.escape(n)+r'(?:0)?(?![\d.])',text)
        cohort=[x for x in rows if x['purpose']=='estimate'];assert len(cohort)==3 and all('derivedNote' in x for x in rows if x not in cohort)
        assert max(x['date'] for x in cohort)==dash['anonymousBrokerEps']['asOf']=='2026-12-16' and pkg['asOfDate']>=max(x['date'] for x in cohort)
        samples={y:sorted(D(str(r['eps'][y])) for r in cohort) for y in ('2026','2027')};assert sum('2028' in x['eps'] for x in cohort)==1
        meds={y:q(median(v)) for y,v in samples.items()}
        displayed=dash['anonymousBrokerEps']['rows']
        assert len(displayed)==2 and {(str(x['fiscalYear']),x['sampleCount'],x['group'],D(str(x['median']))) for x in displayed}=={(y,3,'domestic',v) for y,v in meds.items()}
        note=dash['estimateNote']; assert all(t in note for t in ('6 份','三份','PDF 建檔','2028 年僅一份','不代表市場共識'))
        cagr=q((meds['2027']/meds['2026']-1)*100)
        assert f'{cagr}%' in note and '一年預估增幅' in note
    except (OSError,KeyError,ValueError,TypeError,AssertionError,ArithmeticError,ImportError):
        return [row('broker.emc.aggregate','cagr_recompute','anonymousBrokerEps','BLOCKED','Private originals, sample disclosure, or forecast growth did not reconcile.')]
    result=[row('broker.emc.aggregate','cagr_recompute','anonymousBrokerEps','PASS','Three comparable forecasts re-extracted from six distinct pinned PDFs.'),
            row('broker.emc.forecast-growth','cagr_recompute','estimateNote','PASS','One-year same-cohort forecast EPS growth, never historical.',float(cagr),float(cagr))]
    try:
        matrix=dash['brokerEpsSensitivity'];mult=[D(str(m)) for m in matrix['multiples']];eps=[D(str(v)) for v in matrix['eps']]
        assert matrix['year']==2027 and eps==samples['2027'] and mult==[D(12),D(15),D(18)] and all(t in matrix['note'] for t in ('自行設定','不是歷史區間','目標價'))
        for i,x in enumerate(eps):
            for j,y in enumerate(mult):
                v=float(q(x*y))
                result.append(row(f'broker.emc.matrix.{i+1}.{j+1}','pe_valuation','brokerEpsSensitivity','PASS','Illustrative EPS × P/E; neither target nor normalized EPS.',v,v))
    except (KeyError,ValueError,TypeError,AssertionError,ArithmeticError):
        result.append(row('broker.emc.matrix','pe_valuation','brokerEpsSensitivity','BLOCKED','Matrix inputs or disclosures did not reconcile.'))
    return result

