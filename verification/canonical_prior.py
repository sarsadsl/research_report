"""Canonical package-only review provenance, distinct from formal HTML review.
Never signing authority. Only complete authentic package-only prior transport is eligible.
"""
import hashlib,json,re
from pathlib import Path
from .hashing import sha256_canonical,sha256_text
from .gemini_review import GeminiReviewError


def load_canonical_prior_review(manifest, *, expected_package_hash, depth=0):
    from .codex_review import _checkpoint_read,CODEX_MODEL,CODEX_REASONING_EFFORT
    def fail():raise ValueError('canonical prior proof')
    def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
    try:
        manifest=Path(manifest);base=manifest.parent.resolve()
        if depth>8 or manifest.resolve()!=manifest or manifest.is_symlink():fail()
        m=json.loads(manifest.read_bytes())
        if m.get('schema')=='canonical-review-revision-prior-v1':
            return load_canonical_revision_prior(manifest,m,expected_package_hash=expected_package_hash,depth=depth)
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


def load_canonical_revision_prior(manifest,m,*,expected_package_hash,depth):
    base=manifest.parent.resolve()
    required={'schema','scope','packageHash','parentPackageHash','canonicalArtifactPath','canonicalArtifactSha256','verificationArtifactSha256','parentManifest','parentManifestSha256','parentPackagePath','parentPackageSha256','childPackagePath','childPackageSha256','changedPaths'}
    if set(m)!=required or m['scope']!='CANONICAL_PACKAGE_ONLY' or m['packageHash']!=expected_package_hash or m['parentPackageHash']==m['packageHash'] or m['changedPaths']!=['/sources/6/notes']:raise ValueError('revision manifest')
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
    if validate_acter_disclosure_revision(old_pkg,new_pkg)!=(m['parentPackageHash'],m['packageHash']):raise ValueError('revision package binding')
    if old_ledger['packageHash']!=m['parentPackageHash'] or new_ledger['packageHash']!=m['packageHash'] or old_ledger['fileHashes'][ACTER_PACKAGE_REL]!=m['parentPackageSha256'] or new_ledger['fileHashes'][ACTER_PACKAGE_REL]!=m['childPackageSha256']:raise ValueError('revision ledger package binding')
    if new_ledger.get('revisionParentArtifactHash')!=parent_m['canonicalArtifactSha256'] or new_ledger.get('revisionParentPackageHash')!=m['parentPackageHash']:raise ValueError('revision ledger lineage')
    for key in ('taskHash','sourceRunId','sourceManifestHash','enrichmentManifestHash','brokerStageHash','brokerSummaryHash','privateSourceHashes','historyDerivativeReceiptHash','baseArtifactHash','manifestHash','generatorHash'):
        if key not in old_ledger or old_ledger[key]!=new_ledger.get(key):raise ValueError('revision immutable identity')
    if new_ledger.get('status')!='CANONICAL_DRAFT_CREATED' or new_ledger.get('releaseEligible') is not False or new_ledger.get('independentReview')!='NOT_RUN':raise ValueError('revision false draft approval')
    if new_ledger.get('canonicalRunId')!='canon-'+sha256_canonical({'parentArtifactHash':parent_m['canonicalArtifactSha256'],'childPackageHash':m['packageHash']})[:40]:raise ValueError('revision run id')
    # Return the *old* authentic transport index. Existing Codex checkpoint
    # matching still requires exact current scope, complete prompt, provider,
    # schema, requested model, reasoning effort, CLI version and batch index.
    return m,receipts
