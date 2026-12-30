"""Read-only EPC review scope preparation. Original raw bytes, no private paths in transport.
This is a prerequisite proof, not a completed model review or certificate.
"""
from __future__ import annotations
import hashlib, json, re, pathlib
import pymupdf
from .epc_schema_v11 import validate_package

def sha(raw):return hashlib.sha256(raw).hexdigest()
def canonical(value):return json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode("utf-8")
def require(ok,reason):
    if not ok:raise ValueError(reason)

def build_epc_review_scope(package, raw_registry):
    """raw_registry must come from the existing private source resolver, not author/model output.
    Direct PDF raw bytes and one-based physical pages are re-read for each exact source binding.
    No values are certified by this function: caller must compare/replay extractor receipts and run independent review.
    """
    require(package.get("schemaVersion")=="1.1.0","EPC_SCHEMA_VERSION")
    require(not validate_package(package),"EPC_INVALID_PACKAGE")
    sources={x["id"]:x for x in package["sources"]}; verified={}; pages={}; references=[]
    def walk(value,pointer):
        if isinstance(value,dict):
            if "sourceRefs" in value:
                for i,ref in enumerate(value["sourceRefs"]):
                    sid=ref["sourceId"]; source=sources.get(sid); reg=raw_registry.get(sid); digest=ref["rawSha256"]; page=ref["pdfPage"]
                    require(source and source["evidenceClass"]=="official" and isinstance(source.get("url"),str) and source["url"].startswith("https://") and digest in re.findall(r"(?<![a-f0-9])[a-f0-9]{64}(?![a-f0-9])",source.get("notes","")),"EPC_CANONICAL_SOURCE_BINDING")
                    require(reg and reg.get("rawSha256")==digest and reg.get("url")==source["url"],"EPC_PRIVATE_REGISTRY_BINDING")
                    if sid not in verified:
                        raw=pathlib.Path(reg["path"]).read_bytes(); require(sha(raw)==digest,"EPC_RAW_HASH_CHANGED"); verified[sid]=pymupdf.open(stream=raw,filetype="pdf")
                    doc=verified[sid];require(type(page) is int and 1<=page<=len(doc),"EPC_PAGE_OUT_OF_RANGE")
                    key=(sid,page)
                    if key not in pages:
                        text=doc[page-1].get_text("text",sort=True);require(bool(text.strip()),"EPC_SOURCE_PAGE_EMPTY");compact="\n".join(re.sub(r"[ \t]+"," ",line).strip() for line in text.splitlines() if line.strip());pages[key]={"sourceId":sid,"fileSha256":digest,"pdfPage":page,"textSha256":sha(text.encode("utf8")),"excerptSha256":sha(compact.encode("utf8")),"excerpt":compact,"normalization":"collapse horizontal whitespace and blank lines only"}
                    references.append({"pointer":pointer+"/sourceRefs/"+str(i),"sourceId":sid,"pdfPage":page,"rowLabel":ref["rowLabel"],"periodColumn":ref["periodColumn"],"basis":value.get("basis"),"value":value.get("value")})
            for k,v in value.items():
                if k!="sourceRefs":walk(v,pointer+"/"+k.replace("~","~0").replace("/","~1"))
        elif isinstance(value,list):
            for i,v in enumerate(value):walk(v,pointer+"/"+str(i))
    try:walk(package["epcContractRealization"],"/epcContractRealization")
    finally:
        for doc in verified.values():doc.close()
    require(bool(references),"EPC_REVIEW_SCOPE_EMPTY")
    result={"schema":"epc-review-scope-proof-v1","status":"SOURCE_PAGES_BOUND_NOT_REVIEWED","moduleHash":sha(canonical(package["epcContractRealization"])),"references":references,"pages":[pages[key] for key in sorted(pages)],"sourceCount":len(verified),"signingAllowed":False}
    result["scopeHash"]=sha(canonical(result));return result

# Formal integration prerequisite: exact extra-collection roster. These units
# are not submitted to any model in preview; untouched v1 uses old splitter.
V11_EXTRA_FIELDS=("industryProfiles","industryMetrics","segmentGroups","estimateCohorts","priceSnapshots","valuationReferences","reportCoverage","sectionEligibility","publicFindings","brokerCoveragePublic","sourcePrivacy","epcContractRealization")
def expected_epc_units(package, raw_registry, *, consolidate_privacy=False):
    proof=build_epc_review_scope(package,raw_registry)
    by_page={(p["sourceId"],p["pdfPage"]):p for p in proof["pages"]}
    units=[]
    def make(pointer,value,refs=(),basis_context=None):
        ids=sorted({(r["sourceId"],r["pdfPage"]) for r in refs})
        body={"pointer":pointer,"value":value,"basisContext":basis_context or {},"sourceReferences":list(refs),"sourcePages":[by_page[key] for key in ids]}
        if len(canonical(body).decode("utf8"))>19000:
            if isinstance(value,dict) and "sourceRefs" not in value:
                for k,v in value.items():
                    child=pointer+"/"+k.replace("~","~0").replace("/","~1")
                    selected=[r for r in refs if r["pointer"].startswith(child+"/")]
                    make(child,v,selected,basis_context)
                return
            if isinstance(value,list) and value:
                for i,v in enumerate(value):
                    child=pointer+"/"+str(i);make(child,v,[r for r in refs if r["pointer"].startswith(child+"/")],basis_context)
                return
            raise ValueError("EPC_REVIEW_UNIT_EXCEEDS_SAFE_SCOPE_LIMIT:"+pointer)
        body["unitHash"]=sha(canonical(body));units.append(body)
    for key in V11_EXTRA_FIELDS:
        require(key in package,"EPC_EXTRA_COLLECTION_MISSING")
        value=package[key];pointer="/"+key
        if key=="sourcePrivacy" and consolidate_privacy:
            manifest=source_privacy_metadata(package);full_hash=sha(canonical(manifest));indices={r["sourceId"]:i for i,r in enumerate(value)}
            for start in range(0,len(manifest),12):
                chunk=manifest[start:start+12];idx=[indices[r["sourceId"]] for r in chunk];part=[value[i] for i in idx]
                body={"pointer":pointer,"value":part,"basisContext":{"canonicalIndices":idx},"sourceReferences":[],"sourcePages":[],"privacyMetadataManifest":chunk,"privacyMetadataHash":sha(canonical(chunk)),"privacyFullManifestHash":full_hash}
                require(len(canonical(body).decode("utf8"))<=10000,"EPC_SOURCE_PRIVACY_METADATA_TOO_LARGE")
                body["unitHash"]=sha(canonical(body));units.append(body)
            continue
        if key=="reportCoverage" and consolidate_privacy:
            for i,row in enumerate(value):
                if row.get("status")=="complete" and row.get("frequency") in ("monthly","quarterly"):
                    collection="monthlyRevenue" if row["frequency"]=="monthly" else "actuals"
                    coverage_rows=package[collection] if collection=="monthlyRevenue" else [r for r in package[collection] if r.get("quarter") in (1,2,3,4)]
                    roster=[{"rowId":r["id"],"period":f"{r['year']}-{r['month']:02d}" if collection=="monthlyRevenue" else r["period"],"sourceIds":r["sourceIds"],"rowHash":sha(canonical(r))} for r in coverage_rows]
                    require(len({r["rowId"] for r in roster})==len(roster) and set(row["sourceIds"])=={sid for r in roster for sid in r["sourceIds"]},"EPC_COVERAGE_SOURCE_ROSTER_MISMATCH")
                    body={"pointer":pointer+"/"+str(i),"value":row,"basisContext":{},"sourceReferences":[],"sourcePages":[],"coverageMetadataManifest":roster,"coverageMetadataHash":sha(canonical(roster)),"coverageCollection":collection}
                    require(len(canonical(body).decode("utf8"))<=19000,"EPC_COVERAGE_METADATA_TOO_LARGE");body["unitHash"]=sha(canonical(body));units.append(body)
                else:make(pointer+"/"+str(i),row)
            continue
        if key!="epcContractRealization":
            if isinstance(value,list) and value:
                for i,row in enumerate(value):make(pointer+"/"+str(i),row)
            else:make(pointer,value)
            continue
        for k,sub in value.items():
            path=pointer+"/"+k
            if isinstance(sub,list) and sub:
                for i,row in enumerate(sub):
                    prefix=path+"/"+str(i)
                    make(prefix,row,[r for r in proof["references"] if r["pointer"].startswith(prefix+"/")],{k:row[k] for k in ("id","period","scopeId","currency","scale") if k in row})
            else:make(path,sub,[r for r in proof["references"] if r["pointer"].startswith(path+"/")])
    if consolidate_privacy:
        chunks=[u for u in units if u.get("privacyMetadataManifest") is not None]
        require([row for unit in chunks for row in unit["privacyMetadataManifest"]]==source_privacy_metadata(package),"EPC_PRIVACY_METADATA_INCOMPLETE")
        indices=[i for unit in chunks for i in unit["basisContext"]["canonicalIndices"]];require(sorted(indices)==list(range(len(package["sourcePrivacy"]))),"EPC_PRIVACY_CANONICAL_INDEX_COVERAGE")
    expected={r["pointer"] for r in proof["references"]};covered=[r["pointer"] for unit in units for r in unit["sourceReferences"]]
    require(len(covered)==len(expected) and set(covered)==expected,"EPC_SCOPE_REFERENCE_COVERAGE")
    return {"status":"FORMAL_SCOPE_PLAN_ONLY","scopeHash":proof["scopeHash"],"unitCount":len(units),"referenceCount":len(expected),"units":units,"signingAllowed":False}


def source_privacy_metadata(package):
    """Metadata only: exact roster, not source evidence or a new valuation.
    Raw sources continue through existing independent source/data batches.
    Authorized anonymous aggregate binding is not yet active.
    """
    src=package["sources"];classes=package["sourcePrivacy"];by_id={s["id"]:s for s in src};mapping={r["sourceId"]:r["kind"] for r in classes}
    require(len(src)==len(by_id) and len(classes)==len(mapping) and set(by_id)==set(mapping),"EPC_PRIVACY_ROSTER_MISMATCH")
    rows=[]
    for sid in sorted(by_id):
        s=by_id[sid];kind=mapping[sid]
        require(kind=="public_official" and s.get("evidenceClass")=="official","EPC_PRIVACY_AGGREGATE_OR_NONOFFICIAL_REQUIRES_AUTHENTIC_BINDING")
        url=s.get("url");from urllib.parse import urlsplit
        split=urlsplit(url or "");require(split.scheme=="https" and bool(split.hostname) and not split.username and not split.password and not s.get("attachment") and not s.get("visibility") and bool(s.get("title")) and bool(s.get("provider")),"EPC_PRIVACY_METADATA_INVALID")
        rows.append({"sourceId":sid,"kind":kind,"evidenceClass":s["evidenceClass"],"title":s["title"],"provider":s["provider"],"url":url})
    return rows


def verify_privacy_metadata_manifest(package, manifest, expected_hash):
    require(isinstance(manifest,list) and sha(canonical(manifest))==expected_hash,"EPC_PRIVACY_METADATA_HASH_MISMATCH")
    require(manifest==source_privacy_metadata(package),"EPC_PRIVACY_METADATA_CANONICAL_MISMATCH")
    return True


def verify_privacy_metadata_chunk(package, chunk, chunk_hash, full_hash, indices):
    roster=source_privacy_metadata(package);require(sha(canonical(roster))==full_hash,"EPC_PRIVACY_FULL_METADATA_HASH_MISMATCH")
    require(isinstance(chunk,list) and len(chunk)==len(indices) and len(set(indices))==len(indices) and sha(canonical(chunk))==chunk_hash,"EPC_PRIVACY_CHUNK_MISMATCH")
    by_id={r["sourceId"]:r for r in roster};require(all(type(i) is int and 0<=i<len(package["sourcePrivacy"]) and by_id[package["sourcePrivacy"][i]["sourceId"]]==r for i,r in zip(indices,chunk)),"EPC_PRIVACY_CHUNK_CANONICAL_INDEX_MISMATCH")
    return True
