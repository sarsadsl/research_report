
import unittest
from .recompute import recompute_cagr_checks,recompute_pe_valuation_checks


class TestPublicOnlyRecompute(unittest.TestCase):
    def setUp(self):
        self.pkg={
            "company":{"slug":"test-1234"},
            "dashboard":{"forecastScenario":"public-disclosures-only","headlineForecastYears":[],"cagrCards":[]},
            "forecasts":[],
            "sources":[{"id":"official","evidenceClass":"official"}],
            "earningsQuality":{"valuation":{"epsBasis":"not_applicable","doubleCountChecked":True,
                                           "notes":"No target price or forecast is asserted."}},
        }
    def test_inapplicable_only_for_no_forecasts_no_valuation(self):
        c=recompute_cagr_checks(self.pkg)[0]
        v=recompute_pe_valuation_checks(self.pkg)[0]
        self.assertEqual(c["id"],"cagr.public_actuals_only.not_applicable")
        self.assertEqual(v["id"],"valuation.public_actuals_only.not_applicable")
        self.assertEqual((c["status"],v["status"]),("PASS","PASS"))
    def test_flag_cannot_suppress_claimed_forecasts(self):
        self.pkg["forecasts"]=[{"fiscalYear":2027,"eps":12}]
        self.assertEqual(recompute_cagr_checks(self.pkg)[0]["status"],"NOT_VERIFIED")
        self.assertEqual(recompute_pe_valuation_checks(self.pkg)[0]["status"],"NOT_VERIFIED")
    def test_flag_cannot_suppress_claimed_valuation_or_private_source(self):
        self.pkg["sources"][0]["evidenceClass"]="market_consensus"
        self.assertEqual(recompute_cagr_checks(self.pkg)[0]["status"],"NOT_VERIFIED")

class TestPrimaryContinuesAfterBatchFailure(unittest.TestCase):
    def test_later_batches_run_even_when_first_batch_stays_unavailable(self):
        self._exercise(recover=False)

    def test_single_retry_recovers_without_losing_the_incident(self):
        self._exercise(recover=True)

    def test_bounded_backoff_can_recover_three_transport_failures(self):
        self._exercise(recover=True, attempts_limit=4, fail_first=3)

    def _exercise(self, *, recover, attempts_limit=2, fail_first=1):
        import json
        import subprocess
        from pathlib import Path
        from types import SimpleNamespace
        from unittest.mock import patch
        from .codex_review import run_codex_review
        from .gemini_review import sha256_text

        scope = {"sectionIds": [], "sourceIds": [], "collections": []}
        batches = [SimpleNamespace(batch_id=f"batch-{i:03}", batch_index=i,
                    total_batches=2, scope=scope, prompt=f"TEST-BATCH-{i}")
                   for i in (1, 2)]
        attempts = []
        def runner(args, **kwargs):
            if "--version" in args:
                return subprocess.CompletedProcess(args, 0, "codex-cli 1", "")
            idx = int(kwargs["input"][-1])
            attempts.append(idx)
            if idx == 1 and (not recover or attempts.count(1) <= fail_first):
                return subprocess.CompletedProcess(args, 1, "", "HTTP 503 arbitrary-plaintext")
            path = Path(args[args.index("--output-last-message")+1])
            path.write_text(json.dumps({"schemaVersion":"1.0.0", "batchId":f"batch-{idx:03}",
                            "reviewedScope":scope, "summary":"complete", "findings":[]}), encoding="utf-8")
            return subprocess.CompletedProcess(args, 0, "", "model: gpt-6-luna\nreasoning effort: max\n")

        with patch("verification.codex_review.split_review_context_into_batches", return_value=batches):
            result = run_codex_review({}, runner=runner, model="gpt-6-luna", primary=True,
                                      primary_transport_attempts=attempts_limit)
        self.assertEqual(attempts, [1] * (fail_first + 1 if recover else attempts_limit) + [2])
        self.assertEqual(result.status, "PASS" if recover else "BLOCKED")
        self.assertEqual(result.summary["completedBatches"], 2 if recover else 1)
        self.assertIn("attempt-1:CODEX_CLI_FAILED:exit=1:upstream", result.batches[0].errors)
        self.assertNotIn("arbitrary-plaintext", str(result.batches[0].to_dict()))
        self.assertEqual(result.batches[1].wrapper_status, "CODEX_SUCCESS")

class TestExactPrimaryCheckpoint(unittest.TestCase):
    def test_budget_resume_and_invalidate(self):
        import json, subprocess, tempfile
        from pathlib import Path
        from types import SimpleNamespace
        from unittest.mock import patch
        from .codex_review import run_codex_review
        scope = {"sectionIds": [], "sourceIds": [], "collections": []}
        specs = [SimpleNamespace(batch_id=f"batch-{i:03}", batch_index=i,
                    total_batches=3, scope=scope, prompt=f"TEST-BATCH-{i}") for i in (1,2,3)]
        calls=[]
        def fake(args,**kwargs):
            if "--version" in args:
                return subprocess.CompletedProcess(args,0,"codex-cli synthetic test","" )
            idx=int(kwargs['input'][-1]);calls.append(idx)
            Path(args[args.index('--output-last-message')+1]).write_text(json.dumps({
                "schemaVersion":"1.0.0", "batchId":f"batch-{idx:03}","reviewedScope":scope,
                "summary":"test", "findings":[]}),encoding='utf-8')
            return subprocess.CompletedProcess(args,0,"","model: gpt-6-luna\nreasoning effort: max\n")
        with tempfile.TemporaryDirectory() as tmp, patch('verification.codex_review.split_review_context_into_batches',return_value=specs):
            root=Path(tmp)
            ctx={'package':{'test':1},'reportText':'exact-html-1'}
            first=run_codex_review(ctx,primary=True,runner=fake,checkpoint_dir=root,max_new_calls=2)
            self.assertEqual(first.status,'BLOCKED'); self.assertEqual(calls,[1,2])
            self.assertEqual(first.summary['completedBatches'],2)
            self.assertEqual(first.metadata['errorCode'],'CODEX_REVIEW_BUDGET_STOP')
            second=run_codex_review(ctx,primary=True,runner=fake,checkpoint_dir=root,max_new_calls=1)
            self.assertEqual(second.status,'PASS'); self.assertEqual(calls,[1,2,3])
            self.assertEqual(second.summary['replayedExactBatches'],2)
            self.assertEqual(second.batches[0].started_at_utc,first.batches[0].started_at_utc)
            self.assertEqual(second.batches[0].response_sha256,first.batches[0].response_sha256)
            # Any context change (including HTML alone) requires a new real review.
            changed=run_codex_review(dict(ctx,reportText='exact-html-2'),primary=True,runner=fake,checkpoint_dir=root,max_new_calls=1)
            self.assertEqual(changed.status,'BLOCKED'); self.assertEqual(calls,[1,2,3,1])
            self.assertEqual(changed.summary['replayedExactBatches'],0)
            # Checkpoint corruption is fail-closed, not silently reissued or passed.
            for path in root.glob('batch-*.json'):
                doc=json.loads(path.read_text(encoding='utf-8'))
                if doc['identity']['batchId']=='batch-001':
                    doc['payload']['response']='tampered'
                    path.write_text(json.dumps(doc),encoding='utf-8')
            bad=run_codex_review(ctx,primary=True,runner=fake,checkpoint_dir=root,max_new_calls=3)
            self.assertEqual(bad.status,'BLOCKED'); self.assertEqual(calls,[1,2,3,1])
            self.assertTrue(any('CODEX_CHECKPOINT_INVALID' in x for x in bad.blocked_reasons))

    def test_budget_counts_transport_retries_and_never_saves_failure(self):
        import subprocess,tempfile
        from pathlib import Path
        from types import SimpleNamespace
        from unittest.mock import patch
        from .codex_review import run_codex_review
        scope={"sectionIds":[],"sourceIds":[],"collections":[]}
        spec=SimpleNamespace(batch_id='batch-001',batch_index=1,total_batches=1,scope=scope,prompt='TEST')
        calls=[]
        def fake(args,**kwargs):
            if '--version' in args:return subprocess.CompletedProcess(args,0,'codex-cli test','')
            calls.append(1);return subprocess.CompletedProcess(args,1,'','HTTP 503')
        with tempfile.TemporaryDirectory() as tmp,patch('verification.codex_review.split_review_context_into_batches',return_value=[spec]):
            result=run_codex_review({},primary=True,runner=fake,checkpoint_dir=Path(tmp),max_new_calls=1)
            self.assertEqual(result.status,'BLOCKED');self.assertEqual(calls,[1]);self.assertEqual(list(Path(tmp).glob('*.json')),[])
            self.assertEqual(result.metadata['errorCode'],'CODEX_REVIEW_BUDGET_STOP')

    def test_replay_preserves_blocking_finding_and_original_timestamps(self):
        import json,subprocess,tempfile
        from pathlib import Path
        from .test_gemini_review import _make_synthetic_context, _make_valid_finding_dict
        from .gemini_review import split_review_context_into_batches
        from .codex_review import run_codex_review
        ctx=_make_synthetic_context(); scopes={s.batch_id:s.scope for s in split_review_context_into_batches(ctx,couple_claims_to_sources=True,max_prompt_chars=24000-256)}
        calls=[]
        def fake(args,**kwargs):
            if '--version' in args:return subprocess.CompletedProcess(args,0,'test-cli','')
            calls.append(1); batch=json.loads(kwargs['input'].split('CONTEXT_JSON:\n',1)[1])['batch']['batchId']
            response={'schemaVersion':'1.0.0','batchId':batch,'reviewedScope':{k:list(scopes[batch].get(k,[])) for k in ('sectionIds','collections','sourceIds')},'summary':'test','findings':[_make_valid_finding_dict(severity='P1',disclosureLocation='/dashboard/estimateNote')]}
            Path(args[args.index('--output-last-message')+1]).write_text(json.dumps(response),encoding='utf-8')
            return subprocess.CompletedProcess(args,0,'','model: gpt-6-luna\nreasoning effort: max\n')
        with tempfile.TemporaryDirectory() as tmp:
            first=run_codex_review(ctx,primary=True,runner=fake,checkpoint_dir=Path(tmp)); n=len(calls)
            second=run_codex_review(ctx,primary=True,runner=fake,checkpoint_dir=Path(tmp))
            self.assertEqual(first.status,'BLOCKED'); self.assertEqual(second.status,'BLOCKED'); self.assertEqual(len(calls),n)
            self.assertGreater(first.summary['severityCounts']['P1'],0)
            self.assertEqual(second.summary['severityCounts'],first.summary['severityCounts'])
            self.assertEqual(second.batches[0].completed_at_utc,first.batches[0].completed_at_utc)

class TestExplicitPriorExactReview(unittest.TestCase):
    def test_reuse_only_byte_identical_prior_prompt_and_revalidate(self):
        import json,subprocess,tempfile,hashlib
        from pathlib import Path
        from types import SimpleNamespace
        from unittest.mock import patch
        from .codex_review import run_codex_review
        scope={"sectionIds":[],"sourceIds":[],"collections":[]}
        def specs(variant):return [SimpleNamespace(batch_id=f"batch-{i:03}",batch_index=i,total_batches=2,scope=scope,prompt=f"TEST-BATCH-{i}" if i==1 else f"TEST-BATCH-2-{variant}") for i in (1,2)]
        calls=[]
        def runner(args,**kwargs):
            if '--version' in args:return subprocess.CompletedProcess(args,0,'test-cli','')
            prompt=kwargs['input'];i=1 if prompt.endswith('TEST-BATCH-1') else 2;calls.append(i)
            Path(args[args.index('--output-last-message')+1]).write_text(json.dumps({'schemaVersion':'1.0.0','batchId':f'batch-{i:03}','reviewedScope':scope,'summary':'synthetic','findings':[]}),encoding='utf8')
            return subprocess.CompletedProcess(args,0,'','model: gpt-6-luna\nreasoning effort: max\n')
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp).resolve();old=base/'old';new=base/'new';old.mkdir()
            with patch('verification.codex_review.split_review_context_into_batches',return_value=specs('A')):
                prior=run_codex_review({'package':{'revision':1}},primary=True,runner=runner,checkpoint_dir=old)
            self.assertEqual(prior.status,'PASS');identity=json.loads(next(old.glob('batch-*.json')).read_bytes())['identity']
            record={'reviewProvider':'codex-primary','model':'gpt-6-luna','deterministicStatus':'PASS','modelInvoked':True,'reviewedReportHash':'a'*64,'packageHash':'b'*64,'verifierCodeHash':identity['verifierCodeHash'],'reviewExecution':prior.summary,'batches':[b.to_dict() for b in prior.batches]}
            f=base/'prior.json';f.write_text(json.dumps(record),encoding='utf8');m=base/'manifest.json';m.write_text(json.dumps({'reviewPath':'prior.json','reviewSha256':hashlib.sha256(f.read_bytes()).hexdigest(),'checkpointsDir':'old'}),encoding='utf8')
            # A presentation-only revision can replay every authentic prior prompt
            # with an explicit zero-call budget; changed scope fails closed before
            # the transport, even with a valid prior manifest.
            with patch('verification.codex_review.split_review_context_into_batches',return_value=specs('A')):
                replay=run_codex_review({'package':{'revision':2},'reportText':'new HTML'},primary=True,runner=runner,checkpoint_dir=base/'replay-zero',prior_exact_manifest=m,max_new_calls=0)
                self.assertEqual(replay.status,'PASS');self.assertEqual(replay.summary['newTransportCalls'],0);self.assertEqual(replay.summary['replayedPriorRevisionBatches'],2);self.assertEqual(calls,[1,2])
            with patch('verification.codex_review.split_review_context_into_batches',return_value=specs('B')):
                blocked_zero=run_codex_review({'package':{'revision':2},'reportText':'new HTML'},primary=True,runner=runner,checkpoint_dir=base/'changed-zero',prior_exact_manifest=m,max_new_calls=0)
                self.assertEqual(blocked_zero.status,'BLOCKED');self.assertEqual(blocked_zero.metadata['errorCode'],'CODEX_REVIEW_BUDGET_STOP');self.assertEqual(blocked_zero.summary['newTransportCalls'],0);self.assertEqual(calls,[1,2]);self.assertEqual(blocked_zero.summary['completedBatches'],1)
            with patch('verification.codex_review.split_review_context_into_batches',return_value=specs('B')):
                result=run_codex_review({'package':{'revision':2}},primary=True,runner=runner,checkpoint_dir=new,prior_exact_manifest=m,max_new_calls=1)
                self.assertEqual(result.status,'PASS');self.assertEqual(calls,[1,2,2]);self.assertEqual(result.summary['replayedPriorRevisionBatches'],1);self.assertEqual(result.batches[0].response_sha256,prior.batches[0].response_sha256);self.assertEqual(result.batches[0].completed_at_utc,prior.batches[0].completed_at_utc)
                current_identity=json.loads(next(new.glob('batch-*.json')).read_bytes())['identity']
                current=base/'current.json'
                current.write_text(json.dumps({**record,'verifierCodeHash':current_identity['verifierCodeHash'],'reviewExecution':result.summary,'batches':[b.to_dict() for b in result.batches]}),encoding='utf8')
                composite=base/'composite.json'
                composite.write_text(json.dumps({'reviewPath':'current.json','reviewSha256':hashlib.sha256(current.read_bytes()).hexdigest(),'checkpointsDir':'new','parentManifest':'manifest.json','parentManifestSha256':hashlib.sha256(m.read_bytes()).hexdigest()}),encoding='utf8')
                third=run_codex_review({'package':{'revision':3}},primary=True,runner=runner,checkpoint_dir=base/'third',prior_exact_manifest=composite,max_new_calls=1)
                self.assertEqual(third.status,'PASS',third.metadata);self.assertEqual(calls,[1,2,2]);self.assertEqual(third.summary['replayedPriorRevisionBatches'],2)
                f.write_text('tampered',encoding='utf8')
                bad_chain=run_codex_review({'package':{'revision':3}},primary=True,runner=runner,checkpoint_dir=base/'fourth',prior_exact_manifest=composite,max_new_calls=1)
                self.assertEqual(bad_chain.status,'BLOCKED');self.assertEqual(calls,[1,2,2]);self.assertEqual(bad_chain.metadata['errorCode'],'CODEX_PRIOR_REVIEW_INVALID')
                blocked=run_codex_review({'package':{'revision':2}},primary=True,runner=runner,checkpoint_dir=new,prior_exact_manifest=m,max_new_calls=1)
                self.assertEqual(blocked.status,'BLOCKED');self.assertEqual(calls,[1,2,2]);self.assertEqual(blocked.metadata['errorCode'],'CODEX_PRIOR_REVIEW_INVALID')
