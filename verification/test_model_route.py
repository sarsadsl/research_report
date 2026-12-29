import copy,hashlib,json,subprocess,tempfile,time,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from .model_route import (LUNA,SOL,Route,RoutePolicyError,route_for,cli_overrides,verify_catalog,
    transport_telemetry,validate_telemetry,quota_projection,identity_fields,legacy_telemetry,
    record_usage,daily_summary,routed_transport)
from .hashing import sha256_canonical
from .codex_review import _checkpoint_read,run_codex_review

class RoutePolicyTests(unittest.TestCase):
    def test_exact_route_and_transport(self):
        self.assertEqual(route_for("research_author"),SOL)
        self.assertEqual(route_for("holistic_quality"),SOL)
        self.assertEqual(route_for("formal_review"),LUNA)
        self.assertIn('service_tier="priority"',cli_overrides(LUNA))
        self.assertFalse(any("service_tier" in x for x in cli_overrides(SOL)))
        for bad in ("gpt-5.6-luna","gpt-6.3-astra","gpt-6.2-sol"):
            with self.assertRaises(RoutePolicyError):route_for("formal_review",bad)
        with self.assertRaises(RoutePolicyError):cli_overrides(Route(LUNA.model,"high","priority"))
        header="model: gpt-6-luna\nreasoning effort: max\ntokens used\n1,234"
        t=transport_telemetry(LUNA,header)
        self.assertEqual(t["usageTokens"],1234);self.assertEqual(t["serviceTierEvidence"],"CONFIGURED_NOT_RUNTIME_CONFIRMED")
        self.assertIsNone(t["actualServiceTier"]);validate_telemetry(LUNA,t)
        self.assertEqual(transport_telemetry(LUNA,header+"\nservice tier: priority")["serviceTierEvidence"],"TRANSPORT_CONFIRMED")
        for h in (header+"\nservice tier: default",header+"\nmodel: gpt-6.2-sol",header.replace("max","high")):
            with self.assertRaises(RoutePolicyError):transport_telemetry(LUNA,h)
        sol="model: gpt-6.2-sol\nreasoning effort: high"
        self.assertEqual(transport_telemetry(SOL,sol+"\nservice tier: default")["actualServiceTier"],"default")
        with self.assertRaises(RoutePolicyError):transport_telemetry(SOL,sol+"\nservice tier: priority")
        with self.assertRaises(RoutePolicyError):validate_telemetry(LUNA,{**t,"serviceTierEvidence":"TRANSPORT_CONFIRMED"})

    def test_catalog_and_paid_credit_guard(self):
        current={"models":[{"slug":LUNA.model,"supported_reasoning_levels":[{"effort":"max"}],"service_tiers":[{"id":"priority","name":"Fast"}]}]}
        verify_catalog(LUNA,current)
        with self.assertRaises(RoutePolicyError):verify_catalog(SOL,current)
        changed=copy.deepcopy(current);changed["models"][0]["service_tiers"]=[]
        with self.assertRaises(RoutePolicyError):verify_catalog(LUNA,changed)
        now=int(time.time());q={"rateLimits":{"limitId":"codex","rateLimitReachedType":None,"spendControlReached":None,
            "credits":{"hasCredits":False,"unlimited":False,"balance":"0"},"primary":{"usedPercent":1,"windowDurationMins":300,"resetsAt":now+100},
            "secondary":{"usedPercent":3,"windowDurationMins":10080,"resetsAt":now+100}}}
        self.assertEqual(quota_projection(q,now=now)["paidCredits"],0)
        for change in ("credits","floor","missing","deny"):
            r=copy.deepcopy(q)
            if change=="credits":r["rateLimits"]["credits"]["balance"]="1"
            if change=="floor":r["rateLimits"]["primary"]["usedPercent"]=99
            if change=="missing":del r["rateLimits"]["spendControlReached"]
            if change=="deny":r["ordinaryUsageAllowed"]=False
            with self.assertRaises(RoutePolicyError):quota_projection(r,now=now)

    def test_usage_ledger_and_no_transport_on_failed_quota(self):
        with tempfile.TemporaryDirectory() as d:
            t=transport_telemetry(SOL,"model: gpt-6.2-sol\nreasoning effort: high\ntokens used\n17")
            record_usage(route=SOL,stage="research_author",report_key="2404",started="2026-01-01T00:00:00Z",duration=1,
                         telemetry=t,before={"paidCredits":0},after={"paidCredits":0},status="SUCCESS",ledger_dir=d)
            day=next(Path(d).iterdir()).name;s=daily_summary(d,day);self.assertEqual(s["calls"],1);self.assertEqual(s["models"][SOL.model]["knownTokens"],17)
            args=dict(route=SOL,stage="holistic_quality",report_key="2404",started="2026-01-01T00:05:00Z",before={"paidCredits":0},ledger_dir=d,attempt_id="a"*32)
            record_usage(**args,duration=0,telemetry=None,after=None,status="STARTED")
            self.assertEqual(daily_summary(d,day)["calls"],2)
            record_usage(**args,duration=2,telemetry=t,after={"paidCredits":0},status="SUCCESS")
            self.assertEqual(daily_summary(d,day)["calls"],2);self.assertEqual(daily_summary(d,day)["models"][SOL.model]["knownTokens"],34)
            self.assertEqual(len(s["reports"]),1)
        with patch("verification.model_route.preflight",side_effect=RoutePolicyError("CODEX_QUOTA_STOP")):
            with self.assertRaises(RoutePolicyError):routed_transport(SOL,"fake",{},Path.cwd(),lambda: self.fail("unexpected model"),stage="research_author",report_key="x")

    def test_legacy_prior_replay_not_relabelled_fast(self):
        scope={"sectionIds":[],"sourceIds":[],"collections":[]};sp=SimpleNamespace(batch_id="batch-001",batch_index=1,total_batches=1,scope=scope,prompt="SYNTHETIC")
        ctx={"package":{"revision":1},"fullReport":{"sha256":"a"*64}}
        calls=[]
        def runner(args,**kwargs):
            if "--version" in args:return subprocess.CompletedProcess(args,0,"test-cli","")
            calls.append(args)
            Path(args[args.index("--output-last-message")+1]).write_text(json.dumps({"schemaVersion":"1.0.0","batchId":"batch-001","reviewedScope":scope,"summary":"test","findings":[]}))
            return subprocess.CompletedProcess(args,0,"","model: gpt-6-luna\nreasoning effort: max\nservice tier: priority\n")
        with tempfile.TemporaryDirectory() as d,patch("verification.codex_review.split_review_context_into_batches",return_value=[sp]):
            p=Path(d);old=p/"old";old.mkdir()
            r=run_codex_review(ctx,primary=True,runner=runner,checkpoint_dir=old)
            self.assertEqual(r.status,"PASS");self.assertIn('service_tier="priority"',calls[0])
            f=next(old.glob("batch-*.json"));receipt=json.loads(f.read_bytes());identity=receipt["identity"]
            self.assertEqual(_checkpoint_read(f,identity)["routeTelemetry"]["actualServiceTier"],"priority")
            bad=copy.deepcopy(receipt);bad["payload"].pop("routeTelemetry");bad["payloadHash"]=sha256_canonical(bad["payload"]);f.write_text(json.dumps(bad))
            with self.assertRaises(Exception):_checkpoint_read(f,identity)
            # Synthetic legacy fixture only: original old record had no tier metadata.
            for k in identity_fields(LUNA):identity.pop(k)
            receipt["payload"].pop("routeTelemetry");receipt["payload"].pop("transportHeader");receipt["payloadHash"]=sha256_canonical(receipt["payload"]);f.unlink()
            (old/("batch-"+sha256_canonical(identity)+".json")).write_text(json.dumps(receipt))
            b=r.batches[0].to_dict();b.pop("routeTelemetry");b["rawStderr"]="model: gpt-6-luna\nreasoning effort: max"
            record={"reviewProvider":"codex-primary","model":LUNA.model,"deterministicStatus":"PASS","modelInvoked":True,
                    "reviewedReportHash":"a"*64,"packageHash":sha256_canonical(ctx["package"]),"verifierCodeHash":identity["verifierCodeHash"],
                    "reviewExecution":r.summary,"batches":[b]}
            f=p/"prior.json";f.write_text(json.dumps(record));manifest=p/"manifest.json";manifest.write_text(json.dumps({"reviewPath":"prior.json","reviewSha256":hashlib.sha256(f.read_bytes()).hexdigest(),"checkpointsDir":"old"}))
            replay=run_codex_review(ctx,primary=True,runner=runner,checkpoint_dir=p/"new",prior_exact_manifest=manifest,max_new_calls=0)
            self.assertEqual(replay.status,"PASS");self.assertEqual(len(calls),1)
            self.assertEqual(replay.batches[0].route_telemetry,legacy_telemetry())
