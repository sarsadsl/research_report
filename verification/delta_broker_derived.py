"""Recompute the explicitly historical Delta 2308 domestic forecast exhibit."""
from decimal import Decimal
import hashlib
from pathlib import Path
from statistics import median

from .broker_derived import _amount, _require, _two

ADAPTER_SHA256 = "df93f02b9fe3e6a7b6ba67f312669ab0718a7aadc62604c3be7ea919dec005cd"
CUTOFF = "2026-05-04"
MULTIPLES = (Decimal("35"), Decimal("37.5"), Decimal("40"))

def inputs(root):
    path = Path(root).resolve().parent / "release-private-verifier" / "delta_adapter.py"
    if path.resolve() != path:
        raise ValueError("Untrusted adapter location")
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != ADAPTER_SHA256:
        raise ValueError("Untrusted adapter version")
    scope = {}
    exec(compile(raw, "<pinned private Delta source adapter>", "exec"), scope)
    return scope["verified_inputs"](root)

def check_delta_broker(pkg, root, file, make_check):
    def row(key, cat, ptr, status, message):
        return make_check(check_id=key, category=cat, file_path=file, json_pointer=ptr,
                          status=status, message=message, expected=None, actual=None, source_ids=[])
    path = "/dashboard/brokerDerived"
    matrix_path = "/dashboard/anonymousBrokerEps"
    cagr_id = "broker.delta.cagr.2026_2027"
    try:
        dash = pkg["dashboard"]; data = dash["brokerDerived"]; limits = data["limitations"]
        _require(pkg["company"]["slug"]=="delta-2308" and pkg["company"]["ticker"]=="2308")
        _require((data["currency"], data["group"], data["cutoff"])==("TWD","domestic",CUTOFF))
        _require(CUTOFF<=pkg["asOfDate"] and not pkg["forecasts"] and not dash["cagrCards"])
        _require(pkg["earningsQuality"]["valuation"]["epsBasis"]=="not_applicable")
        _require(not pkg.get("valuation") and not dash.get("valuation") and not pkg["earningsQuality"]["valuation"].get("scenarios"))
        _require(all(s in limits for s in ("歷史", "不代表目前共識", "不是目標價", "4 家內資")))
    except (KeyError, TypeError, ValueError):
        return [row("broker.delta.scope", "cagr_recompute", path, "BLOCKED", "Invalid historical Delta scope or unlabelled forecast/valuation.")]
    try:
        values=inputs(root)
        _require(len(values)==4 and all(len(v)==2 and all(x>0 for x in v) for v in values))
        v={year:_two(median([x[j] for x in values])) for j,year in enumerate((2026,2027))}
    except (ImportError,OSError,ValueError,KeyError,IndexError,TypeError,ArithmeticError):
        return [row("broker.delta.eps.evidence", "cagr_recompute", path+"/cagr", "NOT_VERIFIED", "Exact private Delta forecast sources unavailable or do not match."),
                row("broker.delta.pe.evidence", "pe_valuation", path+"/valuation", "NOT_VERIFIED", "Exact private Delta multiple evidence unavailable or does not match.")]
    out=[]
    try:
        matrix=dash["anonymousBrokerEps"]
        observed={(r["group"],r["fiscalYear"],r["sampleCount"]):_amount(r["median"]) for r in matrix["rows"]}
        _require(matrix["asOf"]==CUTOFF and len(matrix["rows"])==2 and observed=={("domestic",y,4):a for y,a in v.items()})
        out.append(row("broker.delta.eps.matrix","cagr_recompute",matrix_path,"PASS","Exact historical four-house EPS cohort reproduced. Source-basis mismatches are excluded."))
    except (KeyError, TypeError, ValueError, ArithmeticError):
        out.append(row("broker.delta.eps.matrix","cagr_recompute",matrix_path,"BLOCKED","Displayed aggregate does not match the retained cohort."))
    try:
        g=data["cagr"]
        _require((g["startYear"],g["endYear"],g["years"],g["sampleCount"])==(2026,2027,1,4))
        _require(_amount(g["baseEps"])==v[2026] and _amount(g["endEps"])==v[2027] and _amount(g["percent"])==_two((v[2027]/v[2026]-1)*100))
        out.append(row(cagr_id,"cagr_recompute",path+"/cagr","PASS","Forecast median-to-median growth for one year, from the same April/May 2026 historical cohort."));
    except (KeyError, TypeError, ValueError, ArithmeticError):
        out.append(row(cagr_id,"cagr_recompute",path+"/cagr","BLOCKED","EPS growth assumptions or amount disagree."))
    try:
        q=data["valuation"]
        _require((q["fiscalYear"],q["sampleCount"],q["referenceMonth"],q["referenceSampleCount"],q["purpose"])==(2027,4,"2026-05",2,"sensitivity_not_target"))
        _require(_amount(q["eps"])==v[2027] and [_amount(x["multiple"]) for x in q["rows"]]==list(MULTIPLES))
        _require(all(_amount(x["impliedPrice"])==_two(v[2027]*m) for x,m in zip(q["rows"], MULTIPLES)))
        for i in range(3):
            out.append(row(f"broker.delta.pe.sensitivity.{i+1}","pe_valuation",path+f"/valuation/rows/{i}","PASS","35 and 40 are historical FY2027 inputs across the April/May cohort; 37.5 is their illustrative midpoint, not a target."))
    except (KeyError, TypeError, ValueError, ArithmeticError):
        out.append(row("broker.delta.pe.sensitivity","pe_valuation",path+"/valuation","BLOCKED","Historical sensitivity inputs or prices do not reconcile."))
    return out
