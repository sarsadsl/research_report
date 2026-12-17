"""Verify the isolated anonymous MPI report inputs from locally retained originals.
The private archive is not part of the package and is never sent to a model.
"""
from decimal import Decimal, ROUND_HALF_UP
from statistics import median
from pathlib import Path
import hashlib
import json
import re

def _require(ok):
    if not ok:
        raise ValueError("invalid binding")

def _amount(value):
    _require(isinstance(value,(int,float)) and not isinstance(value,bool))
    d=Decimal(str(value))
    _require(d.is_finite())
    return d

def _two(value):
    return value.quantize(Decimal("0.01"),rounding=ROUND_HALF_UP)

def verified_inputs(root):
    # Source-selection code is private, provisioned on the release workstation,
    # and pinned by exact bytes. No package field can choose a code or input path.
    base = Path(root).resolve().parent
    path = base / "release-private-verifier" / "mpi_adapter.py"
    if path.resolve() != path:
        raise ValueError("Untrusted adapter location")
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != "9dbd13041f8292a35e7d2f18caa5aea00731c0aedaabe19e50ff2c42a9f8741b":
        raise ValueError("Untrusted adapter version")
    scope = {}
    exec(compile(raw, "<pinned private broker verifier>", "exec"), scope)
    return scope["verified_inputs"](root)


def check_broker_derived(pkg,root,file,make_check):
    def row(key,cat,ptr,status,msg,exp=None,actual=None):
        return make_check(check_id=key,category=cat,file_path=file,json_pointer=ptr,
                          expected=exp,actual=actual,status=status,message=msg,source_ids=[])
    path="/dashboard/brokerDerived"
    d=pkg["dashboard"]["brokerDerived"]
    try:
        _require(pkg["company"]["slug"]=="mpi-6223" and pkg["company"]["ticker"]=="6223")
        _require(not pkg.get("forecasts") and not pkg["dashboard"].get("cagrCards"))
        _require(pkg["earningsQuality"]["valuation"]["epsBasis"]=="not_applicable" and
                 not pkg["earningsQuality"]["valuation"].get("scenarios"))
        _require(d["group"]=="domestic" and d["currency"]=="TWD" and d["cutoff"]=="2026-11-24")
        _require(d["cutoff"]<=pkg["asOfDate"])
    except (KeyError,TypeError,ValueError,IndexError):
        return [row("broker.derived.scope","cagr_recompute",path,"BLOCKED","Anonymous calculations cannot replace legacy estimates or financial valuation checks.")]
    try:
        v,bands=verified_inputs(root)
    except (ImportError,OSError,ValueError,KeyError,IndexError,TypeError,ArithmeticError):
        return [row("broker.cagr.evidence","cagr_recompute",path+"/cagr","NOT_VERIFIED","Original local evidence missing, changed, or could not be reconciled."),
                row("broker.pe.evidence","pe_valuation",path+"/valuation","NOT_VERIFIED","Original local evidence missing, changed, or could not be reconciled.")]
    out=[]
    try:
        matrix=pkg["dashboard"]["anonymousBrokerEps"]
        _require(matrix["asOf"]==d["cutoff"])
        dom={x["fiscalYear"]:(x["sampleCount"],_amount(x["median"])) for x in matrix["rows"] if x["group"]=="domestic"}
        _require(dom=={y:(2,x) for y,x in v.items()})
        out.append(row("broker.eps.matrix","cagr_recompute","/dashboard/anonymousBrokerEps","PASS","Local PDF re-extraction reconciles three forecast EPS medians from the same two unaffiliated November samples; not issuer actuals or current market consensus."))
    except (ValueError,ArithmeticError,KeyError,TypeError):
        out.append(row("broker.eps.matrix","cagr_recompute","/dashboard/anonymousBrokerEps","BLOCKED","Displayed anonymous matrix differs from the authenticated local forecast cohort."))
    try:
        g=d["cagr"]
        _require((g["startYear"],g["endYear"],g["years"],g["sampleCount"])==(2026,2028,2,2))
        _require(_amount(g["baseEps"])==v[2026] and _amount(g["endEps"])==v[2028])
        result=_two(((v[2028]/v[2026]).sqrt()-1)*100)
        _require(_amount(g["percent"])==result)
        out.append(row("broker.cagr.2026_2028","cagr_recompute",path+"/cagr","PASS","Same-cohort forecast CAGR; two full fiscal-year intervals, NTD per share in both years.",float(result),g["percent"]))
    except (ValueError,ArithmeticError,KeyError,TypeError):
        out.append(row("broker.cagr.2026_2028","cagr_recompute",path+"/cagr","BLOCKED","Forecast base, endpoint, time span, or CAGR differs from local recomputation."))
    try:
        q=d["valuation"]
        _require((q["fiscalYear"],q["sampleCount"],q["referenceMonth"],q["referenceSampleCount"],q["purpose"])==
                 (2027,2,"2026-08",1,"sensitivity_not_target"))
        _require(_amount(q["eps"])==v[2027])
        _require([_amount(y["multiple"]) for y in q["rows"]]==[45,50,55])
        for i,item in enumerate(q["rows"]):
            k=_amount(item["multiple"])
            calc=_two(v[2027]*k)
            _require(bands[0]<=k<=bands[1] and _amount(item["impliedPrice"])==calc)
            out.append(row(f"broker.pe.sensitivity.{i+1}","pe_valuation",path+f"/valuation/rows/{i}","PASS",
                           "November ordinary FY2027 forecast EPS × analyst-selected tick within a separately verified August FY2027 forecast-multiple range. Sensitivity illustration only; not an official or brokerage price target.",float(calc),item["impliedPrice"]))
    except (ValueError,ArithmeticError,KeyError,TypeError):
        out.append(row("broker.pe.sensitivity","pe_valuation",path+"/valuation","BLOCKED","FY2027 EPS, reference provenance, multiplier tick, or computed amount does not reconcile."))
    return out
