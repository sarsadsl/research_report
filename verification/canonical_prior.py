"""Canonical package-only review provenance, distinct from formal HTML review.
Never signing authority. Only complete authentic package-only prior transport is eligible.
"""
import hashlib,json,re
from pathlib import Path
from .hashing import sha256_canonical,sha256_text
from .gemini_review import GeminiReviewError


def load_canonical_prior_review(manifest, *, expected_package_hash, depth=0):
    from .codex_review import _checkpoint_read,CODEX_MODEL,CODEX_REASONING_EFFORT
    from .model_route import legacy_telemetry
    def fail():raise ValueError('canonical prior proof')
    def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
    try:
        manifest=Path(manifest);base=manifest.parent.resolve()
        if depth>8 or manifest.resolve()!=manifest or manifest.is_symlink():fail()
        m=json.loads(manifest.read_bytes())
        if m.get('schema')=='canonical-review-revision-prior-v1':
            return load_canonical_revision_prior(manifest,m,expected_package_hash=expected_package_hash,depth=depth)
        if m.get('schema') in ('canonical-isolated-review-prior-v1','canonical-isolated-review-followup-prior-v1','canonical-isolated-review-r4-terminal-prior-v1'):
            return load_isolated_micron_prior(manifest,m,expected_package_hash=expected_package_hash,depth=depth)
        if m.get('schema')=='canonical-isolated-review-revision-prior-v1':
            return load_isolated_micron_revision_prior(manifest,m,expected_package_hash=expected_package_hash,depth=depth)
        required={'schema','scope','packageHash','canonicalArtifactPath','canonicalArtifactSha256','verificationArtifactPath','verificationArtifactSha256','reviewPath','reviewSha256','originalReviewRelativePath','checkpointsDir','bindingSha256'}
        if set(m) not in (required,required|{'parentManifest','parentManifestSha256'}) or m['schema']!='canonical-review-prior-v1' or m['scope']!='CANONICAL_PACKAGE_ONLY' or m['packageHash']!=expected_package_hash:fail()
        def safe(field, hash_field=None, directory=False):
            p=(base/m[field]);resolved=p.resolve()
            if p.is_symlink() or not resolved.is_relative_to(base) or (not resolved.is_dir() if directory else not resolved.is_file()):fail()
            if hash_field and digest(resolved)!=m[hash_field]:fail()
            return resolved
        canonical=safe('canonicalArtifactPath','canonicalArtifactSha256'); ledger=json.loads(canonical.read_bytes())
        artifact=safe('verificationArtifactPath','verificationArtifactSha256');a=json.loads(artifact.read_bytes())
        rp=safe('reviewPath','reviewSha256');review=json.loads(rp.read_bytes()); cp=safe('checkpointsDir',directory=True)
        binding=cp/'binding.json';
        if binding.is_symlink() or digest(binding)!=m['bindingSha256']:fail()
        b=json.loads(binding.read_bytes()); ar=a['review']; execution=review['reviewExecution'];batches=review['batches']
        if (ledger['packageHash']!=expected_package_hash or a['inputArtifactHash']!=m['canonicalArtifactSha256'] or a['packageHash']!=expected_package_hash or a['canonicalRunId']!=ledger['canonicalRunId'] or a['scope']!='CANONICAL_PACKAGE_ONLY' or a['releaseEligible'] is not False or a['status'] not in ('PASS','BLOCKED') or any(a['checks'][k]['status']!='PASS' for k in ('domain','eps','python'))):fail()
        if a['resultFiles'].get(m['originalReviewRelativePath'])!=m['reviewSha256'] or not re.fullmatch(r'\.research-verification/[a-z0-9-]+/checks/codex-review\.json',m['originalReviewRelativePath']):fail()
        if (review['reviewProvider']!='codex-primary' or review['model']!=CODEX_MODEL or review['modelInvoked'] is not True or review['deterministicStatus']!='PASS' or review['packageHash']!=expected_package_hash or review['reviewedReportHash']!='' or ar.get('reviewedReportHash','')!='' or ar['status']!=review['status'] or ar['reviewExecution']!=execution or ar['model']!=CODEX_MODEL or execution['completedBatches']!=execution['plannedBatches'] or execution['completedBatches']!=len(batches) or not batches):fail()
        if (b['schema']!='canonical-review-checkpoint-binding-v1' or b['packageHash']!=expected_package_hash or b['verifierCodeHash']!=review['verifierCodeHash'] or b['policyHash']!=review['policyHash'] or b['model']!=CODEX_MODEL or b['reasoningEffort']!=CODEX_REASONING_EFFORT):fail()
        inherited={}
        if 'parentManifest' in m:
            parent=safe('parentManifest','parentManifestSha256');_,inherited=load_canonical_prior_review(parent,expected_package_hash=expected_package_hash,depth=depth+1)
        by_id={x['batchId']:x for x in batches};found={}
        if len(by_id)!=len(batches):fail()
        def validate(file,identity,inherited_receipt=False):
            if file.is_symlink() or file.name!='batch-'+sha256_canonical(identity)+'.json':fail()
            saved=_checkpoint_read(file,identity); row=by_id[identity['batchId']]
            if (not saved or row['wrapperStatus']!='CODEX_SUCCESS' or row['model']!=CODEX_MODEL or identity['provider']!='codex-primary' or identity['requestedModel']!=CODEX_MODEL or identity['requestedReasoningEffort']!=CODEX_REASONING_EFFORT or (not inherited_receipt and (identity['contextHash']!=b['contextHash'] or identity['verifierCodeHash']!=review['verifierCodeHash'] or identity['cliVersion']!=b['cliVersion'])) or row['batchIndex']!=identity['batchIndex'] or row['agyVersion']!=identity['cliVersion'] or sha256_canonical(row['scope'])!=identity['scopeHash'] or sha256_text(row['prompt'])!=row['promptSha256'] or row['promptSha256']!=identity['promptHash'] or row['rawStdout']!=saved['response'] or row['responseSha256']!=saved['responseHash'] or row['startedAtUtc']!=saved['startedAt'] or row['completedAtUtc']!=saved['completedAt'] or 'reasoning effort: max' not in row['rawStderr'] or identity['batchId'] in found):fail()
            if saved.get('routeTelemetry') is not None and (row.get('routeTelemetry')!=saved['routeTelemetry'] or row.get('rawStderr')!=saved.get('transportHeader')):fail()
            if saved.get('routeTelemetry') is None and row.get('routeTelemetry') not in (None,legacy_telemetry()):fail()
            found[identity['batchId']]=(file,identity)
        for f in cp.glob('batch-*.json'):validate(f,json.loads(f.read_bytes())['identity'])
        local=len(found)
        for bid in set(by_id)-set(found):
            if bid not in inherited:fail()
            f,i=inherited[bid];validate(f,i,True)
        if (set(found)!=set(by_id) or len(found)-local!=execution.get('replayedPriorRevisionBatches',0)):fail()
        return m,found
    except (OSError,KeyError,TypeError,ValueError) as exc:
        raise GeminiReviewError('Authentic canonical package-only prior review provenance failed',code='CODEX_CANONICAL_PRIOR_INVALID') from exc


# An explicit, one-field source-disclosure revision. No generic cross-package
# opt-out: both complete original review and exact child bytes are authenticated.
ACTER_CROSS_TABLE_NOTE='【跨表差異揭露】2025年合併財報實體頁8銷貨收入為2025年1,057,442、2024年534,247千元；實體頁51主要產品/服務線「高科技設備材料銷售及服務業務」為1,057,443、534,190千元，差+1、-57千元，兩表分類不直接視為一對一，原因未確認；兩表總營收一致。本報告未引用該分項為營收或預估依據。'
ACTER_SOURCE_SHA='bb896160e9f72349b9e03b4b5d44291d198ed87ee5fc60503acec0d2812ad036'
ACTER_PACKAGE_REL='research/acter-5536/research-package.json'


def validate_acter_disclosure_revision(parent,child):
    import copy
    if parent.get('company',{}).get('slug')!='acter-5536' or parent['company'].get('ticker')!='5536':raise ValueError('revision issuer')
    expected=copy.deepcopy(parent);src=expected['sources'][6]
    if src['id']!='acter-2025fy' or src['evidenceClass']!='official' or ACTER_SOURCE_SHA not in src['notes'] or src['url']!='https://www.acter.com.tw/investors/financial-report/report/download/pg2/%E8%81%96%E6%9A%89114Q4%E5%90%88%E4%BD%B5%E8%B2%A1%E5%A0%B1-FINAL.pdf' or ACTER_CROSS_TABLE_NOTE in src['notes']:raise ValueError('revision source')
    src['notes']+=' '+ACTER_CROSS_TABLE_NOTE
    if child!=expected:raise ValueError('revision changed anything other than approved source disclosure')
    return sha256_canonical(parent),sha256_canonical(child)


MICRON_COMMITMENT_FIELDS=[
    '/dashboard/usFiscalResearch/issuerFacts/sca/cashCommitmentsApprox',
    '/dashboard/usFiscalResearch/issuerFacts/sca/financialCommitmentsApprox',
]
MICRON_REMARKS_SHA='73dabf49c126aa2dccb37d1441842459bfb6eb35c16f2aba2e898d3da7f0c32e'
MICRON_PACKAGE_REL='research/mu/research-package.json'


def validate_micron_commitment_revision(parent,child):
    """Only correct the semantic label of the exact pinned issuer commitment."""
    import copy
    company=parent.get('company',{})
    if company.get('slug')!='mu' or company.get('ticker')!='MU' or company.get('market')!='NASDAQ':raise ValueError('revision issuer')
    expected=copy.deepcopy(parent)
    research=expected['dashboard']['usFiscalResearch']
    facts=research['issuerFacts'];sca=facts['sca']
    remarks=[src for src in expected['sources'] if src.get('id')=='micron-fy27q1-remarks']
    if (research['scope']!='US-GAAP-fiscal-quarters' or facts['period']!='2027Q1' or facts['currency']!='USD'
        or facts['amountScale']!='million' or len(remarks)!=1 or remarks[0]['evidenceClass']!='official'
        or remarks[0]['publishedDate']!='2026-12-17'
        or remarks[0]['url']!='https://s25.q4cdn.com/621799436/files/doc_financials/2027/q1/Q1FY27-Prepared-Remarks.pdf'
        or MICRON_REMARKS_SHA not in remarks[0]['notes'] or 'micron-fy27q1-remarks' not in research['sourceIds']
        or sca.get('cashCommitmentsApprox')!=41000 or 'financialCommitmentsApprox' in sca):
        raise ValueError('revision source commitment identity')
    sca['financialCommitmentsApprox']=sca.pop('cashCommitmentsApprox')
    if child!=expected:raise ValueError('revision changes beyond exact commitment label')
    return sha256_canonical(parent),sha256_canonical(child)


MICRON_DIRECT_METHOD_ROWS={
    3:"2023Q1",4:"2023Q2",5:"2023Q3",7:"2024Q1",8:"2024Q2",9:"2024Q3",
    11:"2025Q1",12:"2025Q2",13:"2025Q3",15:"2026Q2",16:"2026Q3",
    17:"2023FY",18:"2024FY",19:"2025FY",20:"2026FY",
}
MICRON_ORIGINAL_GENERIC_METHOD="Original SEC filing or issuer GAAP reconciliation; quarterly Q4 additive flow derivation from FY less YTD, EPS and shares directly disclosed."
MICRON_DIRECT_QUARTER_METHOD="Original SEC Form 10-Q Consolidated Statements of Operations, standalone fiscal-quarter column; flows, diluted EPS and weighted-average diluted shares directly reported."
MICRON_DIRECT_ANNUAL_METHOD="Original SEC Form 10-K Consolidated Statements of Operations, full fiscal-year column; flows, diluted EPS and weighted-average diluted shares directly reported."
MICRON_REVISION_FIELDS=MICRON_COMMITMENT_FIELDS+[f"/claims/{i}/method" for i in MICRON_DIRECT_METHOD_ROWS]


def validate_micron_source_methods_revision(parent,child):
    """Exact source-method and commitment-label correction; no numeric changes."""
    import copy
    expected=copy.deepcopy(parent)
    sca=expected['dashboard']['usFiscalResearch']['issuerFacts']['sca']
    sca['financialCommitmentsApprox']=sca.pop('cashCommitmentsApprox')
    validate_micron_commitment_revision(parent,expected)
    root=Path(__file__).resolve().parents[1]
    pins=json.loads((root/'scripts/fixtures/micron-raw-history-pins.json').read_text(encoding='utf8'))
    actuals={r['period']:r for r in expected['actuals']}
    source_by={src['id']:src for src in expected['sources']}
    if len(expected['claims'])!=21 or len(actuals)!=21 or len(source_by)!=20:raise ValueError('revision historical scope')
    for idx,period in MICRON_DIRECT_METHOD_ROWS.items():
        claim=expected['claims'][idx];row=actuals[period];pin=pins['periods'][period]
        source_id=pin['sourceId'];source=source_by[source_id];source_pin=pins['sources'][source_id]
        if (claim['id']!='mu-'+period.lower()+'-issuer' or claim['method']!=MICRON_ORIGINAL_GENERIC_METHOD
            or claim['evidenceClass']!='official' or claim['sourceIds']!=[source_id] or row['claimIds']!=[claim['id']]
            or row['sourceIds']!=[source_id] or source['evidenceClass']!='official' or source['url']!=source_pin['url']
            or source_pin['sha256'] not in source['notes']
            or row['epsCalculation']['numerator']['sourceId']!=source_id
            or row['epsCalculation']['denominator']['sourceId']!=source_id
            or row['epsCalculation']['numerator']['location']!=pin['numeratorLocation']
            or row['epsCalculation']['denominator']['location']!=pin['denominatorLocation']):
            raise ValueError('revision historical original source binding')
        claim['method']=MICRON_DIRECT_ANNUAL_METHOD if period.endswith("FY") else MICRON_DIRECT_QUARTER_METHOD
    if child!=expected:raise ValueError('revision changes beyond exact commitment and historical method labels')
    return sha256_canonical(parent),sha256_canonical(child)


def load_canonical_revision_prior(manifest,m,*,expected_package_hash,depth):
    base=manifest.parent.resolve()
    required={'schema','scope','packageHash','parentPackageHash','canonicalArtifactPath','canonicalArtifactSha256','verificationArtifactSha256','parentManifest','parentManifestSha256','parentPackagePath','parentPackageSha256','childPackagePath','childPackageSha256','changedPaths'}
    if set(m)!=required or m['scope']!='CANONICAL_PACKAGE_ONLY' or m['packageHash']!=expected_package_hash or m['parentPackageHash']==m['packageHash']:raise ValueError('revision manifest')
    is_micron=m['changedPaths']==MICRON_REVISION_FIELDS
    if not is_micron and m['changedPaths']!=['/sources/6/notes']:raise ValueError('revision manifest')
    def safe(key,hash_key):
        p=base/m[key];resolved=p.resolve()
        if p.is_symlink() or not resolved.is_relative_to(base) or not resolved.is_file() or hashlib.sha256(resolved.read_bytes()).hexdigest()!=m[hash_key]:raise ValueError('revision file hash')
        return resolved
    parent_manifest=safe('parentManifest','parentManifestSha256')
    # Only a complete, immutable actual review proof is acceptable as parent.
    parent_m,receipts=load_canonical_prior_review(parent_manifest,expected_package_hash=m['parentPackageHash'],depth=depth+1)
    if parent_m['schema']!='canonical-review-prior-v1' or parent_m['verificationArtifactSha256']!=m['verificationArtifactSha256']:raise ValueError('revision complete parent review')
    parent_ledger_path=(parent_manifest.parent/parent_m['canonicalArtifactPath']).resolve()
    old_ledger=json.loads(parent_ledger_path.read_bytes())
    new_ledger=json.loads(safe('canonicalArtifactPath','canonicalArtifactSha256').read_bytes())
    old_pkg=json.loads(safe('parentPackagePath','parentPackageSha256').read_bytes())
    new_pkg=json.loads(safe('childPackagePath','childPackageSha256').read_bytes())
    validate=validate_micron_source_methods_revision if is_micron else validate_acter_disclosure_revision
    package_rel=MICRON_PACKAGE_REL if is_micron else ACTER_PACKAGE_REL
    if validate(old_pkg,new_pkg)!=(m['parentPackageHash'],m['packageHash']):raise ValueError('revision package binding')
    if old_ledger['packageHash']!=m['parentPackageHash'] or new_ledger['packageHash']!=m['packageHash'] or old_ledger['fileHashes'][package_rel]!=m['parentPackageSha256'] or new_ledger['fileHashes'][package_rel]!=m['childPackageSha256']:raise ValueError('revision ledger package binding')
    if new_ledger.get('revisionParentArtifactHash')!=parent_m['canonicalArtifactSha256'] or new_ledger.get('revisionParentPackageHash')!=m['parentPackageHash']:raise ValueError('revision ledger lineage')
    immutable=('taskHash','sourceRunId','sourceManifestHash','enrichmentManifestHash','brokerSummaryHash','manifestHash','generatorHash')
    if is_micron:
        immutable+=('formalInputPath','formalInputSha256','sourceCount','brokerReportsVerified','brokerFiveReportThreshold','brokerBasisStatus')
    else:
        immutable+=('brokerStageHash','privateSourceHashes','historyDerivativeReceiptHash','baseArtifactHash')
    for key in immutable:
        if key not in old_ledger or old_ledger[key]!=new_ledger.get(key):raise ValueError('revision immutable identity')
    if new_ledger.get('status')!='CANONICAL_DRAFT_CREATED' or new_ledger.get('releaseEligible') is not False or new_ledger.get('independentReview')!='NOT_RUN':raise ValueError('revision false draft approval')
    if new_ledger.get('canonicalRunId')!='canon-'+sha256_canonical({'parentArtifactHash':parent_m['canonicalArtifactSha256'],'childPackageHash':m['packageHash']})[:40]:raise ValueError('revision run id')
    # Return the *old* authentic transport index. Existing Codex checkpoint
    # matching still requires exact current scope, complete prompt, provider,
    # schema, requested model, reasoning effort, CLI version and batch index.
    return m,receipts

def validate_isolated_terminal_review(review):
    """A package-only isolated partial review is never an eligible prior."""
    from .codex_review import CODEX_MODEL
    x=review['reviewExecution'];batches=review['batches']
    if (review.get('reviewedReportHash')!='' or review.get('model')!=CODEX_MODEL
        or review.get('reviewProvider')!='codex-primary' or review.get('deterministicStatus')!='PASS'
        or review.get('modelInvoked') is not True or review.get('reviewFailureCode') is not None
        or x.get('completedBatches')!=33 or x.get('plannedBatches')!=33 or len(batches)!=33
        or x.get('incompleteBatches')!=0 or x.get('unattemptedBatches')!=0
        or type(x.get('newTransportCalls')) is not int or not 0<=x['newTransportCalls']<=5):
        raise ValueError('isolated terminal package review incomplete or unsafe')
    return x,batches


def load_isolated_micron_prior(manifest,m,*,expected_package_hash,depth):
    """Authenticate actual isolated package-only MU review, never a live ledger/signature.

    This is intentionally not a generic isolated-review exemption. The exact
    existing MU source-method child and its complete original prior are required.
    The original artifact/transport chain remains unchanged.
    """
    from .codex_review import _checkpoint_read,CODEX_MODEL,CODEX_REASONING_EFFORT,_RESPONSE_SCHEMA
    from .model_route import legacy_telemetry
    base=manifest.parent.resolve()
    def fail():raise ValueError('isolated MU prior proof')
    def require(value):
        if not value:fail()
    def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
    required={'schema','scope','packageHash','parentManifest','parentManifestSha256',
      'canonicalArtifactPath','canonicalArtifactSha256','workspaceDir',
      'verificationResultPath','verificationResultSha256','reviewPath','reviewSha256',
      'reviewSummaryPath','reviewSummarySha256','pythonValidationPath','pythonValidationSha256',
      'domainLogPath','domainLogSha256','epsLogPath','epsLogSha256','checkpointsDir','bindingSha256',
      'preflightPath','preflightSha256','contextPath','contextSha256',
      'liveSnapshotProofPath','liveSnapshotProofSha256','sourceLocatorSha256'}
    require(set(m)==required and m['scope']=='CANONICAL_PACKAGE_ONLY'
            and m['packageHash']==expected_package_hash and depth<8)
    def safe(field,hash_field=None,directory=False):
        p=base/m[field];r=p.resolve()
        require(not p.is_symlink() and r.is_relative_to(base)
                and (r.is_dir() if directory else r.is_file()))
        if hash_field:require(digest(r)==m[hash_field])
        return r
    parent_manifest=safe('parentManifest','parentManifestSha256')
    require(parent_manifest!=manifest)
    parent,prior_receipts=load_canonical_prior_review(parent_manifest,expected_package_hash=expected_package_hash,depth=depth+1)
    followup=m['schema']=='canonical-isolated-review-followup-prior-v1'
    require(parent['canonicalArtifactSha256']==m['canonicalArtifactSha256'] and len(prior_receipts)==33)
    r4_terminal=m['schema']=='canonical-isolated-review-r4-terminal-prior-v1'
    if r4_terminal:
        require(parent['schema']=='canonical-isolated-review-revision-prior-v1')
        require(parent['changedPaths']==MICRON_CASH_LOCATOR_FIELDS)
        revision_path=parent_manifest;revision=parent
    elif followup:
        require(parent['schema']=='canonical-isolated-review-prior-v1')
        revision_path=(parent_manifest.parent/parent['parentManifest']).resolve()
        require(revision_path.is_relative_to(parent_manifest.parent.resolve()) and digest(revision_path)==parent['parentManifestSha256'])
        revision=json.loads(revision_path.read_bytes())
    else:
        revision_path=parent_manifest;revision=parent
    if not r4_terminal:
        require(revision['schema']=='canonical-review-revision-prior-v1' and revision['changedPaths']==MICRON_REVISION_FIELDS)
    require(revision['canonicalArtifactSha256']==m['canonicalArtifactSha256'])
    ca=safe('canonicalArtifactPath','canonicalArtifactSha256');child=json.loads(ca.read_bytes())
    require(child['packageHash']==expected_package_hash and child['releaseEligible'] is False
            and child['independentReview']=='NOT_RUN' and child['status']=='CANONICAL_DRAFT_CREATED'
            and child['revisionParentPackageHash']==revision['parentPackageHash'])
    work=safe('workspaceDir',directory=True)
    for name,d in child['fileHashes'].items():
        p=work/name;r=p.resolve()
        require(not p.is_symlink() and r.is_relative_to(work) and r.is_file() and digest(r)==d)
    pkg=json.loads((work/MICRON_PACKAGE_REL).read_bytes())
    require(sha256_canonical(pkg)==expected_package_hash and pkg['company']['slug']=='mu'
            and pkg['company']['ticker']=='MU' and pkg['company']['market']=='NASDAQ'
            and pkg['report']['status']=='draft' and pkg['report']['visibility']=='unlisted')
    # Resolve the authenticated original (live) parent proof, not a fabricated
    # isolated verification-artifacts wrapper. Only the actual source hashes
    # from that original verification may back the isolated canonical result.
    if r4_terminal:
        # The R4 locator revision's full R3/R2/original chain was authenticated
        # recursively above. Traverse the exact three parent manifests again.
        current=revision;current_path=revision_path
        for expected in ('canonical-isolated-review-followup-prior-v1','canonical-isolated-review-prior-v1','canonical-review-revision-prior-v1'):
            nxt=(current_path.parent/current['parentManifest']).resolve()
            require(nxt.is_relative_to(current_path.parent.resolve()) and digest(nxt)==current['parentManifestSha256'])
            current=json.loads(nxt.read_bytes());require(current['schema']==expected);current_path=nxt
        require(current['verificationArtifactSha256']==revision['verificationArtifactSha256'])
        root_parent=(current_path.parent/current['parentManifest']).resolve()
        require(root_parent.is_relative_to(current_path.parent.resolve()) and digest(root_parent)==current['parentManifestSha256'])
        original_manifest=json.loads(root_parent.read_bytes())
    else:
        root_parent=(revision_path.parent/revision['parentManifest']).resolve()
        original_manifest=json.loads(root_parent.read_bytes())
        require(digest(root_parent)==revision['parentManifestSha256'])
    require(original_manifest['schema']=='canonical-review-prior-v1')
    original_art=(root_parent.parent/original_manifest['verificationArtifactPath']).resolve()
    require(digest(original_art)==original_manifest['verificationArtifactSha256'])
    original=json.loads(original_art.read_bytes());source_hashes=original['sourceHashes']
    require(len(source_hashes)==20)
    locator=work/'.research-verification/mu/source-locations.json'
    require(not locator.is_symlink() and digest(locator)==m['sourceLocatorSha256'])
    loc=json.loads(locator.read_bytes());source_by={x['id']:x for x in pkg['sources']}
    require(loc['slug']=='mu' and set(loc['sources'])==set(source_by) and len(source_by)==20)
    for sid,row in loc['sources'].items():
        name=row['path'];p=work/name;r=p.resolve()
        require(re.fullmatch(r'\.research-verification/mu/evidence/official-[0-9]+\.(?:pdf|html)',name)
                and not p.is_symlink() and r.is_relative_to(work) and row['access']=='public'
                and source_by[sid]['evidenceClass']=='official' and source_hashes.get(name)==row['sha256']==digest(r))
    require(set(source_hashes)=={r['path'] for r in loc['sources'].values()})
    # Actual stage output, not a synthesized normal-worker artifact.
    result_path=safe('verificationResultPath','verificationResultSha256')
    review_path=safe('reviewPath','reviewSha256')
    summary_path=safe('reviewSummaryPath','reviewSummarySha256')
    python_path=safe('pythonValidationPath','pythonValidationSha256')
    domain_path=safe('domainLogPath','domainLogSha256');eps_path=safe('epsLogPath','epsLogSha256')
    require(all(p.parent==result_path.parent for p in (review_path,summary_path,python_path,domain_path,eps_path))
            and result_path.parent.is_relative_to(work/'.research-verification/mu'))
    result=json.loads(result_path.read_bytes());review=json.loads(review_path.read_bytes())
    summary=json.loads(summary_path.read_bytes());python=json.loads(python_path.read_bytes())
    domain=json.loads(domain_path.read_text(encoding='utf8'));eps=json.loads(eps_path.read_text(encoding='utf8'))
    require(result['schema']=='canonical-verification-v1' and result['scope']=='CANONICAL_PACKAGE_ONLY'
            and result['releaseEligible'] is False and result['packageHash']==expected_package_hash
            and result['status'] in ('PASS','BLOCKED') and result['review']==summary
            and result['independentReview']==review['status']
            and all(result['checks'][k]['status']=='PASS' for k in ('domain','eps','python')))
    require(domain['result']=='PASS' and domain['packageHash']==expected_package_hash
            and eps['status']=='PASS' and eps['counts']['total']==eps['counts']['pass']==21)
    require(python['status']=='PASS' and python['ok'] is True and python['packageHash']==expected_package_hash
            and python['counts']['PASS']==python['counts']['total']==111
            and result['checks']['python']['counts']==python['counts'])
    require(all(summary.get(k)==review.get(k) for k in ('status','model','reviewProvider',
            'deterministicStatus','modelInvoked','reviewedReportHash','reviewExecution','findingSummary','hashes'))
            and summary['scope']=='CANONICAL_PACKAGE_ONLY' and summary['releaseEligible'] is False
            and review['reviewedReportHash']=='' and review['model']==CODEX_MODEL
            and review['reviewProvider']=='codex-primary' and review['deterministicStatus']=='PASS'
            and review['modelInvoked'] is True and review['packageHash']==expected_package_hash
            and review.get('reviewFailureCode') is None)
    execution,batches=validate_isolated_terminal_review(review)
    # Authenticate the actual captured, actor-free context and exact binding.
    preflight=json.loads(safe('preflightPath','preflightSha256').read_bytes())
    context=json.loads(safe('contextPath','contextSha256').read_bytes())
    require(context['package']==pkg and not any(context.get(k) for k in ('fullReport','reportText','reportHtml'))
            and context['deterministicChecks']['status']=='PASS'
            and context['deterministicChecks']['checks']==python['checks']
            and sha256_canonical(context)==preflight['contextHash']
            and preflight['modelInvoked'] is False and preflight['batchCount']==33
            and preflight['packageHash']==expected_package_hash and preflight['priorManifestSha256']==m['parentManifestSha256'])
    evidence={x['id']:x for x in context['sourceEvidence']}
    require(set(evidence)==set(loc['sources']) and len(context['sourceEvidence'])==20)
    for sid,row in evidence.items():
        require(row['fileSha256']==loc['sources'][sid]['sha256']
                and row['available'] is True and row['restricted'] is False and row['evidenceClass']=='official'
                and sha256_text(row['excerpt'])==row['textSha256'])
    cp=safe('checkpointsDir',directory=True);binding_path=cp/'binding.json'
    require(not binding_path.is_symlink() and digest(binding_path)==m['bindingSha256'])
    b=json.loads(binding_path.read_bytes())
    require(b['schema']=='canonical-review-checkpoint-binding-v1'
            and b['packageHash']==expected_package_hash and b['contextHash']==preflight['contextHash']
            and b['verifierCodeHash']==preflight['verifierCodeHash']==review['verifierCodeHash']==python['verifierCodeHash']
            and b['policyHash']==review['policyHash']==python['policyHash']
            and b['model']==CODEX_MODEL and b['reasoningEffort']==CODEX_REASONING_EFFORT
            and b['cliVersion']==preflight['cliVersion']
            and b['priorCanonicalManifestSha256']==m['parentManifestSha256'])
    live=json.loads(safe('liveSnapshotProofPath','liveSnapshotProofSha256').read_bytes())
    require(live['equal'] is True and live['before']==live['after']
            and live['before']['canonicalArtifactSha256']==original_manifest['canonicalArtifactSha256']
            and live['before']['reviewArtifactSha256']==original_manifest['verificationArtifactSha256'])
    by_id={x['batchId']:x for x in batches};expected_ids={f'batch-{i:03d}' for i in range(1,34)}
    require(set(by_id)==expected_ids and len(by_id)==33)
    fresh=set(preflight['requiresNewGenuineActor']);inherited=set(preflight['exactPriorEligible'])
    if r4_terminal:
        require(result['status']=='PASS' and review['status']=='PASS_WITH_P2' and review['ok'] is True
                and review['findingSummary']['severityCounts']['P0']==review['findingSummary']['severityCounts']['P1']==0
                and all(x['severity']=='P2' and x['disclosureVerified'] is True for x in review['findings'])
                and fresh=={'batch-001','batch-003','batch-004','batch-005','batch-006','batch-007'}
                and len(inherited)==27 and execution['newTransportCalls']<=5)
    elif followup:
        require(fresh=={'batch-006','batch-007'} and len(inherited)==31 and execution['newTransportCalls']<=2)
    else:
        require(len(fresh)==13 and len(inherited)==20)
    require(not(fresh&inherited) and fresh|inherited==expected_ids)
    found={}
    def validate_receipt(file,identity,*,inherited_receipt=False):
        require(not file.is_symlink() and file.name=='batch-'+sha256_canonical(identity)+'.json')
        saved=_checkpoint_read(file,identity);row=by_id[identity['batchId']]
        require(saved and row['wrapperStatus']=='CODEX_SUCCESS' and row['model']==CODEX_MODEL
                and identity['provider']=='codex-primary' and identity['requestedModel']==CODEX_MODEL
                and identity['requestedReasoningEffort']==CODEX_REASONING_EFFORT
                and identity['schemaHash']==sha256_canonical(_RESPONSE_SCHEMA)
                and identity['cliVersion']==b['cliVersion']
                and (inherited_receipt or (identity['contextHash']==b['contextHash'] and identity['verifierCodeHash']==b['verifierCodeHash']))
                and row['batchIndex']==identity['batchIndex'] and row['agyVersion']==identity['cliVersion']
                and sha256_canonical(row['scope'])==identity['scopeHash']
                and sha256_text(row['prompt'])==row['promptSha256']==identity['promptHash']
                and len(row['prompt'])<=24000 and row['rawStdout']==saved['response']
                and row['responseSha256']==saved['responseHash']
                and row['startedAtUtc']==saved['startedAt'] and row['completedAtUtc']==saved['completedAt']
                and 'reasoning effort: max' in row['rawStderr'] and identity['batchId'] not in found)
        require((row.get('routeTelemetry')==saved.get('routeTelemetry') and row.get('rawStderr')==saved.get('transportHeader')) if saved.get('routeTelemetry') is not None else row.get('routeTelemetry') in (None,legacy_telemetry()))
        found[identity['batchId']]=(file,identity)
    for file in cp.glob('batch-*.json'):
        identity=json.loads(file.read_bytes())['identity'];require(identity['batchId'] in fresh)
        validate_receipt(file,identity)
    require(set(found)==fresh)
    for bid in inherited:
        file,identity=prior_receipts[bid];validate_receipt(file,identity,inherited_receipt=True)
    require(set(found)==expected_ids and execution['replayedPriorRevisionBatches']==len(inherited))
    return m,found

MICRON_CASH_BALANCE_LOCATOR_OLD="Issuer release tables 7,10; remarks p8"
MICRON_CASH_BALANCE_LOCATOR_NEW="Issuer release table 7 (balance sheet), tables 8 and 10 (cash flow/adjusted FCF); Prepared Remarks p8 (cash flow and financing deposits), p9 (cash/debt summary)."
MICRON_CASH_LOCATOR_FIELDS=["/dashboard/usFiscalResearch/issuerFacts/locators/cashBalance"]


def validate_micron_cash_locator_revision(parent,child):
    """One exact source locator correction; no numerical or forecast changes."""
    import copy
    company=parent.get('company',{})
    if company.get('slug')!='mu' or company.get('ticker')!='MU' or company.get('market')!='NASDAQ':
        raise ValueError('cash locator revision issuer')
    expected=copy.deepcopy(parent);research=expected['dashboard']['usFiscalResearch']
    facts=research['issuerFacts'];loc=facts['locators']
    issuer=[x for x in expected['sources'] if x.get('id')=='micron-fy27q1-issuer']
    remarks=[x for x in expected['sources'] if x.get('id')=='micron-fy27q1-remarks']
    if (research['scope']!='US-GAAP-fiscal-quarters' or facts['period']!='2027Q1' or facts['currency']!='USD'
        or facts['amountScale']!='million' or loc['cashBalance']!=MICRON_CASH_BALANCE_LOCATOR_OLD
        or len(issuer)!=1 or len(remarks)!=1 or issuer[0]['evidenceClass']!='official' or remarks[0]['evidenceClass']!='official'
        or issuer[0]['publishedDate']!='2026-12-17' or remarks[0]['publishedDate']!='2026-12-17'
        or issuer[0]['url']!='https://investors.micron.com/news/press-release/2026/Micron-Technology-Inc--Reports-Record-Results-for-the-First-Quarter-of-Fiscal-2027/default.aspx'
        or '1f811f2a246899eb6a9a7fc2d0f60391a08db22b806f681b33f73e516d43e52e' not in issuer[0]['notes']
        or remarks[0]['url']!='https://s25.q4cdn.com/621799436/files/doc_financials/2027/q1/Q1FY27-Prepared-Remarks.pdf'
        or MICRON_REMARKS_SHA not in remarks[0]['notes']
        or not {'micron-fy27q1-issuer','micron-fy27q1-remarks'}<=set(research['sourceIds'])):
        raise ValueError('cash locator revision original source identity')
    loc['cashBalance']=MICRON_CASH_BALANCE_LOCATOR_NEW
    if child!=expected:raise ValueError('cash locator revision changed other fields')
    return sha256_canonical(parent),sha256_canonical(child)


def load_isolated_micron_revision_prior(manifest,m,*,expected_package_hash,depth):
    """Only exact MU cash locator child of a complete authenticated R3 prior."""
    base=manifest.parent.resolve()
    required={'schema','scope','packageHash','parentPackageHash','canonicalArtifactPath','canonicalArtifactSha256',
        'verificationArtifactSha256','parentManifest','parentManifestSha256','parentPackagePath','parentPackageSha256',
        'childPackagePath','childPackageSha256','changedPaths'}
    if (set(m)!=required or m['scope']!='CANONICAL_PACKAGE_ONLY' or m['packageHash']!=expected_package_hash
            or m['parentPackageHash']==m['packageHash'] or m['changedPaths']!=MICRON_CASH_LOCATOR_FIELDS or depth>=8):
        raise ValueError('isolated cash locator child manifest')
    def safe(key,hash_key):
        p=base/m[key];r=p.resolve()
        if p.is_symlink() or not r.is_relative_to(base) or not r.is_file() or hashlib.sha256(r.read_bytes()).hexdigest()!=m[hash_key]:
            raise ValueError('isolated cash locator child file hash')
        return r
    parent_path=safe('parentManifest','parentManifestSha256')
    parent,receipts=load_canonical_prior_review(parent_path,expected_package_hash=m['parentPackageHash'],depth=depth+1)
    if parent['schema']!='canonical-isolated-review-followup-prior-v1' or len(receipts)!=33:raise ValueError('cash locator complete R3 prior required')
    # Link the original genuine live blocked verification, never an isolated
    # result presented as a live artifact.
    p2=(parent_path.parent/parent['parentManifest']).resolve()
    if hashlib.sha256(p2.read_bytes()).hexdigest()!=parent['parentManifestSha256']:raise ValueError('cash locator R2 prior hash')
    m2=json.loads(p2.read_bytes());rev=(p2.parent/m2['parentManifest']).resolve()
    if hashlib.sha256(rev.read_bytes()).hexdigest()!=m2['parentManifestSha256']:raise ValueError('cash locator original revision hash')
    original_revision=json.loads(rev.read_bytes())
    if (original_revision['schema']!='canonical-review-revision-prior-v1'
            or original_revision['verificationArtifactSha256']!=m['verificationArtifactSha256']):
        raise ValueError('cash locator original live blocked receipt')
    ledger_path=(parent_path.parent/parent['canonicalArtifactPath']).resolve()
    if hashlib.sha256(ledger_path.read_bytes()).hexdigest()!=parent['canonicalArtifactSha256']:raise ValueError('cash locator parent artifact hash')
    old_ledger=json.loads(ledger_path.read_bytes());new_ledger=json.loads(safe('canonicalArtifactPath','canonicalArtifactSha256').read_bytes())
    old_pkg=json.loads(safe('parentPackagePath','parentPackageSha256').read_bytes());new_pkg=json.loads(safe('childPackagePath','childPackageSha256').read_bytes())
    if validate_micron_cash_locator_revision(old_pkg,new_pkg)!=(m['parentPackageHash'],m['packageHash']):
        raise ValueError('cash locator package binding')
    if (old_ledger['packageHash']!=m['parentPackageHash'] or new_ledger['packageHash']!=m['packageHash']
            or old_ledger['fileHashes'][MICRON_PACKAGE_REL]!=m['parentPackageSha256']
            or new_ledger['fileHashes'][MICRON_PACKAGE_REL]!=m['childPackageSha256']
            or new_ledger.get('revisionParentArtifactHash')!=parent['canonicalArtifactSha256']
            or new_ledger.get('revisionParentPackageHash')!=m['parentPackageHash']):
        raise ValueError('cash locator child ledger lineage')
    immutable=('taskHash','sourceRunId','sourceManifestHash','enrichmentManifestHash','brokerSummaryHash','manifestHash','generatorHash',
               'formalInputPath','formalInputSha256','sourceCount','brokerReportsVerified','brokerFiveReportThreshold','brokerBasisStatus')
    for key in immutable:
        if key not in old_ledger or old_ledger[key]!=new_ledger.get(key):raise ValueError('cash locator immutable original inputs changed')
    if (new_ledger.get('status')!='CANONICAL_DRAFT_CREATED' or new_ledger.get('releaseEligible') is not False
            or new_ledger.get('independentReview')!='NOT_RUN'
            or new_ledger.get('canonicalRunId')!='canon-'+sha256_canonical({'parentArtifactHash':parent['canonicalArtifactSha256'],'childPackageHash':m['packageHash']})[:40]):
        raise ValueError('cash locator child not unreviewed canonical draft')
    return m,receipts
