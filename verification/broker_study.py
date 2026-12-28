"""Recompute anonymous broker study from private raw originals and model receipts.
No private material is included in the package or emitted in check results.
"""
from pathlib import Path
import hashlib,json,re,zipfile,io
from .hashing import sha256_canonical
from .broker_study_rules import require,aggregate,project_broker_study,DataError

def digest(data):return hashlib.sha256(data).hexdigest()

def safe_file(base,rel,sha):
    require(isinstance(rel,str) and re.fullmatch(r'[A-Za-z0-9._/-]+',rel) and not rel.startswith('/') and '..' not in Path(rel).parts,'BROKER_PRIVATE_PATH_INVALID')
    p=base/rel;require(p.resolve(strict=True).is_relative_to(base.resolve(strict=True)) and not p.is_symlink(),'BROKER_PRIVATE_PATH_INVALID')
    data=p.read_bytes();require(digest(data)==sha,'BROKER_PRIVATE_FILE_HASH_MISMATCH');return data,p

def source_docs(base,record,declared):
    raw,_=safe_file(base,record['rawPath'],declared['sha256']);ex,exfile=safe_file(base,record['extractionPath'],record['extractionSha256']);report=json.loads(ex)
    require(report['schema']=='research-source-extraction-v1' and report['sourceSha256']==declared['sha256'],'BROKER_EXTRACTION_ORIGINAL_MISMATCH')
    groups={}
    for u in report['units']:
        require(digest(u['text'].encode('utf-8'))==u['textSha256'],'BROKER_PAGE_HASH_MISMATCH')
        if u.get('image'):
            rel=exfile.parent.relative_to(base)/u['image'];safe_file(base,rel.as_posix(),u['imageSha256'])
        groups.setdefault((u['member'],u['memberSha256']),[]).append(u)
    require(len(groups)==report['memberCount'] and len(report['units'])>=1,'BROKER_EXTRACTION_COVERAGE_MISMATCH')
    if declared['mediaType']=='zip':
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            members=[m for m in z.infolist() if not m.is_dir()];require(0<len(members)<=100 and sum(m.file_size for m in members)<=100*1024*1024,'BROKER_ZIP_SIZE_LIMIT')
            require(len({m.filename for m in members})==len(members),'BROKER_ZIP_DUPLICATE_NAMES');files={(m.filename,digest(x)):x for m in members if (x:=z.read(m)) is not None}
    else:files={(None,declared['sha256']):raw}
    require(set(files)==set(groups),'BROKER_MEMBER_COVERAGE_MISMATCH')
    docs={}
    for key,units in groups.items():
        require(all(u['kind']==units[0]['kind'] for u in units),'BROKER_UNIT_KIND_INVALID');pages=[u.get('page',1) for u in units]
        require(pages==list(range(1,len(units)+1)) and any(u['text'].strip() for u in units),'BROKER_PAGE_COVERAGE_MISMATCH')
        if units[0]['kind']=='pdf':
            import pymupdf
            with pymupdf.open(stream=files[key],filetype='pdf') as pdf:
                require(not pdf.needs_pass and len(pdf)==len(units),'BROKER_PDF_PAGE_COUNT_MISMATCH')
                for page,u in zip(pdf,units):
                    if u['method']=='pdf-text':require(page.get_text('text',sort=True)==u['text'],'BROKER_NATIVE_TEXT_MISMATCH')
                    else:require('ocr' in u['method'] and bool(u.get('image')),'BROKER_OCR_EVIDENCE_MISSING')
        docs[key[1]]={n:u['text'] for n,u in zip(pages,units)}
    return docs

def recompute_study(root,pkg):
    base=Path(root)/'.research-verification'/pkg['company']['slug']/'broker-study';bundle=json.loads((base/'bundle.json').read_bytes());require(bundle['schema']=='private-broker-study-bundle-v1','BROKER_BUNDLE_SCHEMA')
    task_raw,_=safe_file(base,bundle['taskPath'],bundle['taskHashBytes']);task=json.loads(task_raw);require(sha256_canonical({k:v for k,v in task.items() if k not in ('taskSha256','run_id')})==task['taskSha256'],'BROKER_BUNDLE_TASK_HASH_MISMATCH');require(task['slug']==pkg['company']['slug'] and task['company']['ticker']==pkg['company']['ticker'] and task['asOfDate']==pkg['dashboard']['brokerStudy']['asOf'] and task['asOfDate']<=pkg['asOfDate'],'BROKER_BUNDLE_TASK_IDENTITY')
    manifest_raw,_=safe_file(base,bundle['sourceManifestPath'],bundle['sourceManifestHash']);sm=json.loads(manifest_raw);require(sm['taskHash']==task['taskSha256'] and sm['run_id']==task['run_id'] and sm['status']=='SOURCES_READY','BROKER_BUNDLE_MANIFEST_MISMATCH')
    decl={x['id']:x for x in task['sources'] if x['evidenceClass']=='third-party/broker'};acquired={x['sourceId']:x for x in sm['sources']};rec={x['sourceId']:x for x in bundle['sourceRecords']};require(len(rec)==len(bundle['sourceRecords']) and set(rec)==set(decl),'BROKER_BUNDLE_SOURCE_COVERAGE')
    pages={}
    for k,r in rec.items():
        src=decl[k];a=acquired[k];require(src['sha256']==a['rawSha256'] and r['extractionSha256']==a['extractionSha256'] and a['hashVerified'] is True,'BROKER_BUNDLE_INPUT_BINDING')
        for h,vals in source_docs(base,r,src).items():
            require(h not in pages or pages[h]==vals,'BROKER_DUPLICATE_EXTRACTION_MISMATCH');pages[h]=vals
    inventory={'documents':[{'documentSha256':h} for h in pages]};pairs=[];seen=set()
    for r in bundle['reviewedPairs']:
        p,_=safe_file(base,r['proposalPath'],r['proposalHash']);q,_=safe_file(base,r['reviewPath'],r['reviewHash']);p=json.loads(p);q=json.loads(q);proposal=p['proposed'];h=proposal['documentSha256'];require(h not in seen and h in pages and q['documentSha256']==h,'BROKER_BUNDLE_PAIR_IDENTITY');seen.add(h)
        require(p['releaseEligible'] is False and q['releaseEligible'] is False and q['schema']=='private-broker-independent-v1' and q['proposalSha256']==digest(json.dumps(proposal,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()),'BROKER_BUNDLE_REVIEW_UNBOUND');pairs.append((proposal,q['review']))
    excluded=set(bundle['excludedDocumentHashes']);require(len(excluded)==len(bundle['excludedDocumentHashes']) and not seen&excluded and seen|excluded==set(pages),'BROKER_BUNDLE_DOCUMENT_COVERAGE')
    # Current comparison must start at the latest company filing, not arbitrary broker dates.
    quarterly=[r['period'] for r in pkg['actuals'] if re.fullmatch(r'\d{4}Q[1-4]',r['period'])]; latest=max(quarterly,default=None);dates=[s['publishedDate'] for s in pkg['sources'] if s.get('evidenceClass')=='official' and s.get('publishedDate') and s['publishedDate']<=task['asOfDate'] and latest in s.get('coveredPeriods',[])];cutoff=max(dates,default=None)
    summary=aggregate(inventory,pages,pairs,task['company']['ticker'],task['company']['name'],task['asOfDate'],cutoff)
    study,sensitivity=project_broker_study(summary,task['asOfDate']);require(pkg['dashboard']['brokerStudy']==study and pkg['dashboard']['brokerEpsSensitivity']==sensitivity,'BROKER_PUBLIC_PROJECTION_MISMATCH')
    return study,sensitivity

def check(pkg,root,file,make_check):
    def row(id,st,msg,ptr='/dashboard/brokerStudy',expected=None,actual=None):return make_check(check_id=id,category='pe_valuation',file_path=file,json_pointer=ptr,status=st,message=msg,expected=expected,actual=actual,source_ids=[])
    if root is None or not (Path(root)/'.research-verification'/pkg['company']['slug']/'broker-study'/'bundle.json').is_file():return [row('broker.generic.evidence','NOT_VERIFIED','Private broker bundle required for independent recomputation.')]
    try:study,sensitivity=recompute_study(root,pkg)
    except (OSError,KeyError,ValueError,TypeError,IndexError,ArithmeticError,ImportError):return [row('broker.generic.evidence','BLOCKED','Private original, independent receipt, source coverage or public aggregate did not reconcile.')]
    return [row('broker.generic.evidence','PASS','Original and independent receipt coverage; overall five-report rule and dated anonymized statistics verified.'),*[row(f'broker.generic.matrix.{i+1}.{j+1}','PASS','Reference-only EPS × P/E scenario verified.','/dashboard/brokerEpsSensitivity',round(e*m,2),round(e*m,2)) for i,e in enumerate(sensitivity['eps']) for j,m in enumerate(sensitivity['multiples'])]]
