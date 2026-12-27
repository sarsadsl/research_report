"""Rejected model protocol responses remain blocked and auditable."""
import json
import subprocess
import unittest
from pathlib import Path
from .codex_review import run_codex_review
from .test_gemini_review import _make_synthetic_context


class RejectedTraceTests(unittest.TestCase):
    def test_wrong_scope_is_retained_without_an_approval(self):
        def runner(args, **kwargs):
            if '--version' in args:
                return subprocess.CompletedProcess(args,0,'codex-cli synthetic','')
            prompt=kwargs['input']
            self.assertLessEqual(len(prompt),24000)
            self.assertIn('reviewedScope 必須完整複製',prompt)
            ctx=json.loads(prompt.split('CONTEXT_JSON:\n',1)[1])
            output={'schemaVersion':'1.0.0','batchId':ctx['batch']['batchId'],
                    'summary':'synthetic wrong scope','reviewedScope':{'sectionIds':[],'collections':[],'sourceIds':[]},'findings':[]}
            Path(args[args.index('--output-last-message')+1]).write_text(json.dumps(output),encoding='utf-8')
            return subprocess.CompletedProcess(args,0,'','model: gpt-6-luna\nreasoning effort: max\n')
        result=run_codex_review(_make_synthetic_context(),primary=True,model='gpt-6-luna',runner=runner)
        self.assertEqual(result.status,'BLOCKED')
        self.assertEqual(len(result.batches),1)
        trace=result.batches[0]
        self.assertEqual(trace.wrapper_status,'CODEX_REJECTED')
        self.assertIn('CODEX_RESPONSE_SCOPE',trace.errors)
        self.assertIn('synthetic wrong scope',trace.raw_stdout)
        self.assertEqual(len(trace.response_sha256),64)
        self.assertIsNone(trace.parsed_response)


    def test_quota_stops_remaining_batches_and_retains_real_first_result(self):
        from unittest.mock import patch
        from .gemini_review import split_review_context_into_batches
        ctx=_make_synthetic_context()
        specs=split_review_context_into_batches(ctx,couple_claims_to_sources=True)
        self.assertTrue(specs)
        # Inject additional planned batches, not model results. First response is valid,
        # second returns actual process failure class; third must not be invoked.
        calls=[]
        def runner(args, **kwargs):
            if '--version' in args:
                return subprocess.CompletedProcess(args,0,'codex-cli synthetic','')
            self.assertEqual(args[args.index('--model')+1],'gpt-6-luna')
            self.assertIn('model_reasoning_effort="max"',args)
            calls.append(args)
            if len(calls)>1:
                return subprocess.CompletedProcess(args,1,'','You have hit your usage limit. Try again later.')
            actual=json.loads(kwargs['input'].split('CONTEXT_JSON:\n',1)[1])
            output={'schemaVersion':'1.0.0','batchId':actual['batch']['batchId'],
                    'summary':'synthetic success','reviewedScope':{k:list(specs[0].scope.get(k,[])) for k in ('sectionIds','collections','sourceIds')},'findings':[]}
            Path(args[args.index('--output-last-message')+1]).write_text(json.dumps(output),encoding='utf-8')
            return subprocess.CompletedProcess(args,0,'','model: gpt-6-luna\nreasoning effort: max\n')
        with patch('verification.codex_review.split_review_context_into_batches',return_value=[specs[0]]*3):
            result=run_codex_review(ctx,primary=True,model='gpt-6-luna',runner=runner)
        self.assertEqual(len(calls),2)
        self.assertEqual(result.status,'BLOCKED')
        self.assertEqual(result.metadata['errorCode'],'CODEX_QUOTA_EXHAUSTED')
        self.assertEqual(result.summary['plannedBatches'],3)
        self.assertEqual(result.summary['unattemptedBatches'],1)
        self.assertEqual(result.summary['completedBatches'],1)
        self.assertEqual(result.batches[0].wrapper_status,'CODEX_SUCCESS')
        self.assertEqual(result.batches[1].wrapper_status,'CODEX_BATCH_INCOMPLETE')


class FixedProfileTests(unittest.TestCase):
    def test_primary_override_blocked_before_cli(self):
        def never(*a,**kw):
            self.fail('Must not invoke Codex for a conflicting model')
        result=run_codex_review(_make_synthetic_context(),primary=True,model='gpt-6.3-astra',runner=never)
        self.assertEqual(result.status,'BLOCKED')
        self.assertEqual(result.metadata['errorCode'],'CODEX_MODEL_POLICY')
    def test_runtime_effort_mismatch_blocks(self):
        calls=[]
        def runner(args,**kwargs):
            if '--version' in args:
                return subprocess.CompletedProcess(args,0,'codex-cli synthetic','')
            calls.append(args)
            return subprocess.CompletedProcess(args,0,'','model: gpt-6-luna\nreasoning effort: medium\n')
        result=run_codex_review(_make_synthetic_context(),primary=True,runner=runner)
        self.assertEqual(result.status,'BLOCKED')
        self.assertEqual(len(calls),1)
        self.assertIn('CODEX_REASONING_UNCONFIRMED',result.batches[0].errors)


if __name__ == '__main__':
    unittest.main()
