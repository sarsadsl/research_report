"""Private versioned EPC broker coverage derived from genuine historical originals.
No private publisher names or originals in public projection; no new model.
"""
import hashlib,json,re
from pathlib import Path
from datetime import date
import pymupdf
from .broker_study import recompute_study,safe_file
from .broker_study_rules import publisher_key
from .lk_broker_scope import verify as verify_lk
from .hashing import sha256_canonical,sha256_bytes
from .epc_review_plan import require

SCHEMA="epc-private-historical-broker-coverage-v1"
def read(p):return json.loads(Path(p).read_bytes())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def text_sha(s):return hashlib.sha256(s.encode("utf8")).hexdigest()

def generic_rows(pkg,broker_root):
    # Recompute original task/manifest/PDF full page text/independent receipts,
    # including original official cutoff and the exact anonymized projection.
    study,_=recompute_study(broker_root,pkg)
    base=Path(broker_root)/".research-verification"/pkg["company"]["slug"]/"broker-study"
    bundle=read(base/"bundle.json");rows=[]
    for r in bundle["reviewedPairs"]:
        pp,_=safe_file(base,r["proposalPath"],r["proposalHash"]);rr,_=safe_file(base,r["reviewPath"],r["reviewHash"])
        proposal=json.loads(pp)["proposed"];review=json.loads(rr)["review"]
        if review["reportVerdict"]!="PASS":continue
        dt=date.fromisoformat(proposal["reportDate"]).isoformat()
        require(dt<=pkg["asOfDate"] and review["documentSha256"]==proposal["documentSha256"],"EPC_BROKER_COVERAGE_REPORT_ID_DATE")
        rows.append({"documentSha256":proposal["documentSha256"],"publisherKeyHash":text_sha(publisher_key(review["publisherName"])),"reportDate":dt,"directCompany":proposal["reportType"]=="direct-company","originalProposalSha256":r["proposalHash"],"originalIndependentReviewSha256":r["reviewHash"]})
    require(len(rows)==study["validBrokerReports"],"EPC_BROKER_COVERAGE_VALID_COUNT")
    return rows,sha(base/"bundle.json")

def lk_rows(pkg,broker_root,metadata):
    verify_lk(pkg,broker_root)
    base=Path(broker_root)/".research-verification"/pkg["company"]["slug"]
    audit=read(base/"broker-review-input.json");src=Path(read(base/"broker-source-root.json")["sourceRoot"]).resolve(strict=True)
    require(len(metadata)==13 and {x["file"] for x in metadata}=={x["file"] for x in audit},"EPC_LK_BROKER_METADATA_ROSTER")
    known={x["file"]:x["sha256"] for x in audit};rows=[]
    for item in metadata:
        require(set(item)=={"file","documentSha256","publisherPrivate","publisherPage","reportDate","datePage","directCompany","companyPage"},"EPC_LK_BROKER_METADATA_SHAPE")
        f=(src/item["file"]).resolve(strict=True);require(f.is_relative_to(src) and sha(f)==known[item["file"]]==item["documentSha256"],"EPC_LK_BROKER_METADATA_ORIGINAL")
        require(type(item["directCompany"]) is bool and all(type(item[k]) is int for k in ("publisherPage","datePage","companyPage")),"EPC_LK_BROKER_METADATA_TYPE")
        dt=date.fromisoformat(item["reportDate"]);require(dt.isoformat()<=pkg["asOfDate"],"EPC_LK_BROKER_METADATA_DATE")
        with pymupdf.open(f) as doc:
            require(all(1<=item[k]<=len(doc) for k in ("publisherPage","datePage","companyPage")),"EPC_LK_BROKER_METADATA_PAGE")
            texts={k:doc[item[k]-1].get_text("text",sort=True) for k in ("publisherPage","datePage","companyPage")}
        pub=item["publisherPrivate"];require(len(publisher_key(pub))>=2 and publisher_key(pub) in publisher_key(texts["publisherPage"]),"EPC_LK_BROKER_METADATA_PUBLISHER")
        dregex=rf"{dt.year}\s*(?:年|[./-])\s*0?{dt.month}\s*(?:月|[./-])\s*0?{dt.day}(?!\d)"
        require(re.search(dregex,texts["datePage"]),"EPC_LK_BROKER_METADATA_DATE_RAW")
        t=texts["companyPage"];company="亞翔" in t or "亚翔" in t or "L&K" in t
        require(company and (not item["directCompany"] or re.search(r"\b6139\b",t)),"EPC_LK_BROKER_METADATA_COMPANY")
        rows.append({"documentSha256":item["documentSha256"],"publisherKeyHash":text_sha(publisher_key(pub)),"reportDate":dt.isoformat(),"directCompany":item["directCompany"],"pageEvidenceSha256":{k:text_sha(v) for k,v in texts.items()}})
    return rows,sha(base/"broker-review-input.json")

def project(rows):
    require(len(rows)==len({r["documentSha256"] for r in rows}) and len(rows)>=5,"EPC_BROKER_COVERAGE_FLOOR")
    dates=sorted(r["reportDate"] for r in rows);d=sum(r["directCompany"] for r in rows)
    require(d>=1,"EPC_BROKER_COVERAGE_NO_DIRECT")
    return {"validReports":len(rows),"distinctInstitutions":len({r["publisherKeyHash"] for r in rows}),"directCompanyReports":d,"sourceWindowStart":dates[0],"sourceWindowEnd":dates[-1],"countedAsResearchFloor":True,"scopeNote":"本次研究沿用並重新核對上述期間的既有有效券商報告原件；並非新增報告或最新券商共識。預估樣本、日期及口徑仍以各圖表揭露為準。"}

def build_proof(pkg,broker_root,lk_metadata=None):
    slug=pkg["company"]["slug"];require(pkg["schemaVersion"]=="1.1.0","EPC_BROKER_COVERAGE_SCHEMA")
    if slug=="lk-6139":rows,source=lk_rows(pkg,broker_root,lk_metadata)
    else:
        require(slug in ("uis-2404","acter-5536") and lk_metadata is None,"EPC_BROKER_COVERAGE_ISSUER")
        rows,source=generic_rows(pkg,broker_root)
    projection=project(rows)
    proof={"schema":SCHEMA,"slug":slug,"asOfDate":pkg["asOfDate"],"historicalOriginalReceiptSha256":source,"rows":rows,"lkMetadataPrivate":lk_metadata,"publicProjection":projection,"newModelReview":False,"releaseEligible":False}
    return proof

def verify_coverage(pkg,root,broker_root):
    path=Path(root)/".research-verification"/pkg["company"]["slug"]/"epc-broker-coverage-proof.json"
    require(path.is_file() and path.resolve()==path.absolute() and not path.is_symlink(),"EPC_BROKER_COVERAGE_PRIVATE_PROOF")
    proof=read(path);require(proof["schema"]==SCHEMA and proof["releaseEligible"] is False and proof["newModelReview"] is False,"EPC_BROKER_COVERAGE_PROOF_SCHEMA")
    actual=build_proof(pkg,broker_root,proof["lkMetadataPrivate"])
    require(actual==proof and pkg["brokerCoveragePublic"]==actual["publicProjection"],"EPC_BROKER_COVERAGE_PROJECTION_MISMATCH")
    return actual["publicProjection"],sha256_canonical(actual)
