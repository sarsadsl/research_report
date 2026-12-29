import hashlib,json,subprocess,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from .codex_review import run_codex_review,_load_prior_exact_review
from .hashing import sha256_canonical
from .codex_primary import compare_final_replay, revalidate_final_review
from .test_gemini_review import _make_synthetic_context,_make_valid_finding_dict
import copy


class TestPartialPrefix(unittest.TestCase):
    def test_budget_pause_is_authenticated_but_not_approval(self):
        scope={"sectionIds":[],"sourceIds":["src-ir-deck"],"collections":["dashboard"]}
        def specs(v):
            return [SimpleNamespace(batch_id=f"batch-{i:03}",batch_index=i,total_batches=3,scope=scope,prompt=f"PREFIX-{i}" if i!=2 else f"PREFIX-2-{v}") for i in (1,2,3)]
        calls=[]
        def runner(args,**kwargs):
            if '--version' in args:return subprocess.CompletedProcess(args,0,'test-cli','')
            prompt=kwargs['input'];i=1 if prompt.endswith('PREFIX-1') else 3 if prompt.endswith('PREFIX-3') else 2;calls.append(i)
            Path(args[args.index('--output-last-message')+1]).write_text(json.dumps({'schemaVersion':'1.0.0','batchId':f'batch-{i:03}','reviewedScope':scope,'summary':'synthetic','findings':[_make_valid_finding_dict(severity='P1')] if i==2 and prompt.endswith('PREFIX-2-A') else []}),encoding='utf8')
            return subprocess.CompletedProcess(args,0,'','model: gpt-6-luna\nreasoning effort: max\n')
        context={**_make_synthetic_context(),'fullReport':{'sha256':'a'*64}}
        expected=(sha256_canonical(context['package']),'a'*64)
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp).resolve();old=base/'old';old.mkdir();attempt=base/'attempt-0';attempt.mkdir()
            with patch('verification.codex_review.split_review_context_into_batches',return_value=specs('A')):
                prior=run_codex_review(context,primary=True,runner=runner,checkpoint_dir=old,max_new_calls=2)
            self.assertEqual(prior.status,'BLOCKED');self.assertEqual(prior.summary['completedBatches'],2);self.assertEqual(prior.summary['severityCounts']['P1'],1)
            identity=json.loads(next(old.glob('batch-*.json')).read_bytes())['identity']
            counts=prior.summary
            record={'reviewProvider':'codex-primary','model':'gpt-6-luna','deterministicStatus':'PASS','modelInvoked':True,'reviewedReportHash':expected[1],'packageHash':expected[0],'verifierCodeHash':identity['verifierCodeHash'],'reviewExecution':counts,'batches':[b.to_dict() for b in prior.batches],'status':'BLOCKED','ok':False,'reviewFailureCode':'CODEX_REVIEW_BUDGET_STOP','slug':'test','findings':[f.to_dict() for f in prior.findings],'findingSummary':{'severityCounts':prior.summary['severityCounts'],'totalFindings':len(prior.findings)},'hashes':{},'startedAtUtc':'start','completedAtUtc':'end'}
            f=attempt/'codex-primary-review.json';f.write_text(json.dumps(record),encoding='utf8')
            rel=base/'release.json';rr={k:record[k] for k in ('reviewProvider','model','modelInvoked','status','ok','deterministicStatus','reviewFailureCode','reviewedReportHash','reviewExecution','findingSummary','hashes','startedAtUtc','completedAtUtc')};rr['recordPath']='.research-verification/test/releases/x/attempt-0/codex-primary-review.json'
            rel.write_text(json.dumps({'status':'REVIEW_PAUSED','reason':'CODEX_REVIEW_BUDGET_STOP','slug':'test','review':rr}),encoding='utf8')
            mh=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
            m=base/'manifest.json';manifest={'reviewPath':'attempt-0/codex-primary-review.json','reviewSha256':mh(f),'checkpointsDir':'old','partialKind':'formal-budget-paused-prefix-v1','partialReleasePath':'release.json','partialReleaseSha256':mh(rel)}
            m.write_text(json.dumps(manifest),encoding='utf8')
            self.assertEqual(len(_load_prior_exact_review(m,expected_partial=expected)[1]),2)
            for invalid in [('b'*64,expected[1]),(expected[0],'b'*64),None]:
                with self.assertRaises(Exception):_load_prior_exact_review(m,expected_partial=invalid)
            with patch('verification.codex_review.split_review_context_into_batches',return_value=specs('A')):
                unchanged=run_codex_review(context,primary=True,runner=runner,checkpoint_dir=base/'unchanged',prior_exact_manifest=m,max_new_calls=0)
                self.assertEqual(unchanged.status,'BLOCKED');self.assertEqual(unchanged.summary['severityCounts']['P1'],1)
                self.assertEqual(calls,[1,2])
            with patch('verification.codex_review.split_review_context_into_batches',return_value=specs('B')):
                blocked=run_codex_review(context,primary=True,runner=runner,checkpoint_dir=base/'zero',prior_exact_manifest=m,max_new_calls=0)
                self.assertEqual(blocked.status,'BLOCKED');self.assertEqual(blocked.summary['completedBatches'],1)
                self.assertEqual(blocked.summary['replayedPriorRevisionBatches'],1);self.assertEqual(calls,[1,2])
                complete=run_codex_review(context,primary=True,runner=runner,checkpoint_dir=base/'new',prior_exact_manifest=m,max_new_calls=2)
                self.assertEqual(complete.status,'PASS');self.assertEqual(complete.summary['completedBatches'],3);self.assertEqual(calls,[1,2,2,3])
                self.assertEqual(complete.batches[0].completed_at_utc,prior.batches[0].completed_at_utc)
                current_identity=json.loads(next((base/'new').glob('batch-*.json')).read_bytes())['identity']
                full=base/'full.json';full.write_text(json.dumps({**record,'status':'PASS','ok':True,'reviewFailureCode':None,'verifierCodeHash':current_identity['verifierCodeHash'],'reviewExecution':complete.summary,'batches':[b.to_dict() for b in complete.batches]}),encoding='utf8')
                composite=base/'composite.json';composite.write_text(json.dumps({'reviewPath':'full.json','reviewSha256':mh(full),'checkpointsDir':'new','parentManifest':'manifest.json','parentManifestSha256':mh(m)}),encoding='utf8')
                self.assertEqual(len(_load_prior_exact_review(composite)[1]),3)
                # Independently rebuild exact plan + replay all receipts with zero transport.
                replay=run_codex_review(context,primary=True,runner=runner,checkpoint_dir=base/'new',prior_exact_manifest=m,max_new_calls=0)
                self.assertEqual(replay.status,'PASS');self.assertEqual(calls,[1,2,2,3])
                def final_record(r):
                    return {**record,'status':'PASS','ok':True,'reviewFailureCode':None,
                         'reviewExecution':r.summary,'batches':[b.to_dict() for b in r.batches],
                         'findings':[f.to_dict() for f in r.findings],
                         'findingSummary':{'severityCounts':r.summary['severityCounts'],'totalFindings':len(r.findings)},
                         'promptSha256':r.prompt_sha256,'responseSha256':r.response_sha256,
                         'priorExactManifestSha256':r.metadata['priorExactManifestSha256']}
                final,replayed=final_record(complete),final_record(replay)
                self.assertEqual(compare_final_replay(final,replayed),3)
                for key,value in [('priorExactManifestSha256',None),('status','BLOCKED'),('model','gpt-6.2-sol'),('findings',[{'severity':'P1'}]),('batches',[]),('reviewedReportHash','b'*64),('responseSha256','f'*64)]:
                    tampered={**final,key:value}
                    with self.assertRaises(ValueError):compare_final_replay(tampered,replayed)
                changed=copy.deepcopy(replayed);changed['reviewExecution']['newTransportCalls']=1
                with self.assertRaises(ValueError):compare_final_replay(final,changed)
                # Any missing genuinely new batch prevents completion, even though a partial parent exists.
                removed=next((base/'new').glob('batch-*.json'));saved=removed.read_bytes();removed.unlink()
                with self.assertRaises(Exception):_load_prior_exact_review(composite)
                removed.write_bytes(saved)
            rr['reviewExecution']={'completedBatches':3};rel.write_text(json.dumps({'status':'REVIEW_PAUSED','reason':'CODEX_REVIEW_BUDGET_STOP','slug':'test','review':rr}),encoding='utf8');manifest['partialReleaseSha256']=mh(rel);m.write_text(json.dumps(manifest),encoding='utf8')
            with self.assertRaises(Exception):_load_prior_exact_review(m,expected_partial=expected)
