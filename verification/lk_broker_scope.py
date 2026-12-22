"""LK 6139 private original verification; receipts contain no raw brokerage content."""
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
import hashlib,json,re

def verify(pkg,root):
    import pymupdf
    if not __debug__:raise ValueError("Run validation without optimization")
    assert (pkg["company"]["slug"],pkg["company"]["ticker"])==("lk-6139","6139")
    d=Path(root)/".research-verification/lk-6139"
    audit=json.loads((d/"broker-review-input.json").read_bytes())
    base=Path(json.loads((d/"broker-source-root.json").read_bytes())["sourceRoot"]).resolve(strict=True)
    assert len(audit)==len({x["file"] for x in audit})==len({x["sha256"] for x in audit})==13
    assert {x["file"] for x in audit}=={f"s{i:02}.pdf" for i in range(1,14)}
    first={}
    for rec in audit:
        src=(base/rec["file"]).resolve(strict=True);src.relative_to(base)
        raw=src.read_bytes();assert hashlib.sha256(raw).hexdigest()==rec["sha256"]
        with pymupdf.open(stream=raw,filetype="pdf") as doc:
            assert len(doc)>0 and all(x.get_text().strip() for x in doc)
            first[rec["file"]]=doc[0].get_text(sort=True)
    text=first["s01.pdf"]
    assert re.search(r"2026\s*年\s*9\s*月\s*29\s*日",text)
    assert re.search(r"稅後EPS\(元\)\s+62\.18\s+90\.83\s+110\.62[^\n]*19\.51",text)
    for file,vals in [("s09.pdf",("59.38","59.91")),("s11.pdf",("55.79","88.13")),("s13.pdf",("51.89","101.15"))]:
        assert all(v in first[file] for v in vals)
    d=pkg["dashboard"]
    assert d["forecastScenario"]=="broker-reference-sensitivity" and not d.get("anonymousBrokerEps") and not pkg["forecasts"]
    assert d["historicalBrokerEpsReference"]=={"asOf":"2026-09-29","sampleCount":1,"basis":"as-presented","rows":[{"fiscalYear":2026,"eps":62.18},{"fiscalYear":2027,"eps":90.83},{"fiscalYear":2028,"eps":110.62}]}
    assert all(x in d["estimateNote"] for x in ("13 份","單一券商","無 Q3 後","不代表最新市場共識","調整後 EPS","不併入","59.38","59.91","19.51"))
    m=d["brokerEpsSensitivity"];round2=lambda v:v.quantize(Decimal(".01"),rounding=ROUND_HALF_UP)
    eps=[round2(Decimal("90.83")*f) for f in (Decimal(".90"),Decimal(1),Decimal("1.10"))]
    assert m["year"]==2027 and m["eps"]==list(map(float,eps)) and m["multiples"]==[8,11,14]
    assert "試算假設" in m["note"] and "非目標價" in m["note"]
    return [[float(round2(v*k)) for k in m["multiples"]] for v in eps]

def check(pkg,root,file,make):
    def row(key,field,st,msg,expected=None,actual=None):
        return make(check_id=key,category="pe_valuation",file_path=file,json_pointer="/dashboard/"+field,status=st,message=msg,expected=expected,actual=actual,source_ids=[],node_for_hash=pkg["dashboard"])
    if root is None or not (Path(root)/".research-verification/lk-6139/broker-review-input.json").exists():
        return [row("broker.lk.reference","historicalBrokerEpsReference","NOT_VERIFIED","Original-source verification required.")]
    try: matrix=verify(pkg,root)
    except (OSError,KeyError,ValueError,TypeError,AssertionError,ArithmeticError,ImportError):
        return [row("broker.lk.reference","historicalBrokerEpsReference","BLOCKED","Private source, scope or arithmetic did not reconcile.")]
    return [row("broker.lk.reference","historicalBrokerEpsReference","PASS","13 unique originals, historical single source, adjusted estimates not pooled."),
        *[row(f"broker.lk.matrix.{i+1}.{j+1}","brokerEpsSensitivity","PASS","Reference-only calculation.",v,v) for i,rs in enumerate(matrix) for j,v in enumerate(rs)]]
