"""TEST ONLY synthetic receipts; never used for real review or publication."""
import json,subprocess,tempfile,hashlib,unittest,copy
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from verification.codex_review import run_codex_review
from verification.canonical_prior import load_canonical_prior_review,ACTER_CROSS_TABLE_NOTE,ACTER_SOURCE_SHA,ACTER_PACKAGE_REL
from verification.hashing import sha256_canonical
from verification.gemini_review import GeminiReviewError
scope={'sectionIds':[],'sourceIds':[],'collections':[]}
def specs(variant):return [SimpleNamespace(batch_id=f'batch-{i:03}',batch_index=i,total_batches=3,scope=scope,prompt=f'TEST-BATCH-{i}' if i!=2 else f'TEST-BATCH-2-{variant}') for i in (1,2,3)]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,o):p.write_text(json.dumps(o,ensure_ascii=False),encoding='utf8');return p
class ChildPrior(unittest.TestCase):
 def test_exact_child_prior(self):
  pkg={'company':{'slug':'acter-5536','ticker':'5536'},'sources':[{} for _ in range(6)]+[{'id':'acter-2025fy','evidenceClass':'official','notes':ACTER_SOURCE_SHA,'url':'https://www.acter.com.tw/investors/financial-report/report/download/pg2/%E8%81%96%E6%9A%89114Q4%E5%90%88%E4%BD%B5%E8%B2%A1%E5%A0%B1-FINAL.pdf'}],'number':1}
  child=copy.deepcopy(pkg);child['sources'][6]['notes']+=' '+ACTER_CROSS_TABLE_NOTE
  ph=sha256_canonical(pkg);ch=sha256_canonical(child);calls=[]
  def runner(args,**kwargs):
   if '--version' in args:return subprocess.CompletedProcess(args,0,'test-cli','')
   prompt=kwargs['input'];i=next(i for i in (1,2,3) if f'TEST-BATCH-{i}' in prompt);calls.append(i)
   finding={'claim':'Synthetic value','file':'research-package.json','jsonPointer':'/number','sourceLocation':'test fixture','expected':'1','actual':'2','difference':'1','severity':'P0','risk':'test fixture','remediation':'test fixture','sourceIds':[],'disclosureLocation':None}
   findings=[finding] if i==3 or i==2 and prompt.endswith('TEST-BATCH-2-A') else []
   Path(args[args.index('--output-last-message')+1]).write_text(json.dumps({'schemaVersion':'1.0.0','batchId':f'batch-{i:03}','reviewedScope':scope,'summary':'synthetic fixture only','findings':findings}),encoding='utf8');return subprocess.CompletedProcess(args,0,'','model: gpt-6-luna\nreasoning effort: max\n')
  with tempfile.TemporaryDirectory() as tmp:
   base=Path(tmp).resolve();old=base/'old';old.mkdir();new=base/'new';context={'package':pkg};newctx={'package':child}
   with patch('verification.codex_review.split_review_context_into_batches',return_value=specs('A')):prior=run_codex_review(context,primary=True,runner=runner,checkpoint_dir=old)
   self.assertEqual(prior.summary['completedBatches'],3);self.assertEqual(prior.status,'BLOCKED');self.assertEqual(prior.summary['severityCounts']['P0'],2)
   identity=json.loads(next(old.glob('batch-*.json')).read_bytes())['identity'];code=identity['verifierCodeHash'];policy='a'*64
   binding=write(old/'binding.json',{'schema':'canonical-review-checkpoint-binding-v1','packageHash':ph,'contextHash':sha256_canonical(context),'verifierCodeHash':code,'policyHash':policy,'model':'gpt-6-luna','reasoningEffort':'max','cliVersion':'test-cli'})
   parentpkg=write(base/'parent-package.json',pkg);childpkg=write(base/'child-package.json',child)
   imm={k:k+'-TEST' for k in ('taskHash','sourceRunId','sourceManifestHash','enrichmentManifestHash','brokerStageHash','brokerSummaryHash','privateSourceHashes','historyDerivativeReceiptHash','baseArtifactHash','manifestHash','generatorHash')}
   parentledger={'packageHash':ph,'canonicalRunId':'TEST-ONLY','fileHashes':{ACTER_PACKAGE_REL:sha(parentpkg)},**imm}
   ledger=write(base/'canonical.json',parentledger)
   record={'status':'BLOCKED','reviewProvider':'codex-primary','model':'gpt-6-luna','deterministicStatus':'PASS','modelInvoked':True,'reviewedReportHash':'','packageHash':ph,'verifierCodeHash':code,'policyHash':policy,'reviewExecution':prior.summary,'batches':[b.to_dict() for b in prior.batches]}
   review=write(base/'prior.json',record);rel='.research-verification/acter-5536/checks/codex-review.json'
   artifact=write(base/'artifact.json',{'scope':'CANONICAL_PACKAGE_ONLY','status':'BLOCKED','releaseEligible':False,'packageHash':ph,'canonicalRunId':'TEST-ONLY','inputArtifactHash':sha(ledger),'checks':{k:{'status':'PASS'} for k in ('domain','eps','python')},'resultFiles':{rel:sha(review)},'review':{k:record[k] for k in ('status','model','reviewedReportHash','reviewExecution')}})
   m=write(base/'manifest.json',{'schema':'canonical-review-prior-v1','scope':'CANONICAL_PACKAGE_ONLY','packageHash':ph,'canonicalArtifactPath':'canonical.json','canonicalArtifactSha256':sha(ledger),'verificationArtifactPath':'artifact.json','verificationArtifactSha256':sha(artifact),'reviewPath':'prior.json','reviewSha256':sha(review),'originalReviewRelativePath':rel,'checkpointsDir':'old','bindingSha256':sha(binding)})
   childledger={**parentledger,'packageHash':ch,'canonicalRunId':'canon-'+sha256_canonical({'parentArtifactHash':sha(ledger),'childPackageHash':ch})[:40],'revisionParentArtifactHash':sha(ledger),'revisionParentPackageHash':ph,'fileHashes':{ACTER_PACKAGE_REL:sha(childpkg)},'status':'CANONICAL_DRAFT_CREATED','releaseEligible':False,'independentReview':'NOT_RUN'}
   cl=write(base/'child-ledger.json',childledger)
   cm=write(base/'child-manifest.json',{'schema':'canonical-review-revision-prior-v1','scope':'CANONICAL_PACKAGE_ONLY','packageHash':ch,'parentPackageHash':ph,'canonicalArtifactPath':'child-ledger.json','canonicalArtifactSha256':sha(cl),'verificationArtifactSha256':sha(artifact),'parentManifest':'manifest.json','parentManifestSha256':sha(m),'parentPackagePath':'parent-package.json','parentPackageSha256':sha(parentpkg),'childPackagePath':'child-package.json','childPackageSha256':sha(childpkg),'changedPaths':['/sources/6/notes']})
   _,index=load_canonical_prior_review(cm,expected_package_hash=ch);self.assertEqual(len(index),3)
   with self.assertRaises(GeminiReviewError):load_canonical_prior_review(m,expected_package_hash=ch)
   orig={p:p.read_bytes() for p in (cm,cl,childpkg,m,ledger,parentpkg,artifact,review)}
   for mode in ('parent-proof-tamper','child-file-tamper','rehash-numeric-change','immutable-evidence-tamper','wrong-changed-path','parent-package-tamper','wrong-child-run'):
    mm=json.loads(orig[cm]);ll=json.loads(orig[cl]);cc=json.loads(orig[childpkg])
    if mode=='parent-proof-tamper':m.write_bytes(b'tamper')
    elif mode=='child-file-tamper':childpkg.write_bytes(b'tamper')
    elif mode=='rehash-numeric-change':
     cc['number']=2;write(childpkg,cc);mm['packageHash']=sha256_canonical(cc);mm['childPackageSha256']=sha(childpkg);ll['packageHash']=mm['packageHash'];ll['fileHashes'][ACTER_PACKAGE_REL]=sha(childpkg);ll['canonicalRunId']='canon-'+sha256_canonical({'parentArtifactHash':sha(ledger),'childPackageHash':mm['packageHash']})[:40];write(cl,ll);mm['canonicalArtifactSha256']=sha(cl);write(cm,mm)
    elif mode=='immutable-evidence-tamper':ll['privateSourceHashes']='tampered';write(cl,ll);mm['canonicalArtifactSha256']=sha(cl);write(cm,mm)
    elif mode=='wrong-changed-path':mm['changedPaths']=['/number'];write(cm,mm)
    elif mode=='parent-package-tamper':parentpkg.write_bytes(b'tamper')
    elif mode=='wrong-child-run':ll['canonicalRunId']='other';write(cl,ll);mm['canonicalArtifactSha256']=sha(cl);write(cm,mm)
    with self.subTest(mode=mode),self.assertRaises(GeminiReviewError):load_canonical_prior_review(cm,expected_package_hash=mm['packageHash'])
    for p,data in orig.items():p.write_bytes(data)
   with patch('verification.codex_review.split_review_context_into_batches',return_value=specs('B')):
    result=run_codex_review(newctx,primary=True,runner=runner,checkpoint_dir=new,prior_canonical_manifest=cm,max_new_calls=1)
    self.assertEqual(calls,[1,2,3,2]);self.assertEqual(result.summary['replayedPriorRevisionBatches'],2);self.assertEqual(result.summary['severityCounts']['P0'],1);self.assertEqual(result.status,'BLOCKED');self.assertEqual(result.batches[2].completed_at_utc,prior.batches[2].completed_at_utc)
    forbidden=run_codex_review({**newctx,'reportText':'formal HTML'},primary=True,runner=runner,checkpoint_dir=base/'html',prior_canonical_manifest=cm,max_new_calls=1);self.assertEqual(forbidden.metadata['errorCode'],'CODEX_CANONICAL_PRIOR_POLICY')
if __name__=='__main__':unittest.main(verbosity=2)
