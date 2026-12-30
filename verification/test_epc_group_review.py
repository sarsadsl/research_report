import unittest,copy,json
from .epc_group_review import strict_group_response,prepare_grouped_transport,authenticate_grouped_receipt
from .epc_packing_preview import group_payload
from .gemini_review import ReviewBatchSpec,_build_prompt_from_batch_payload
from .hashing import sha256_text

class GroupResponseTests(unittest.TestCase):
    def test_exact_per_unit_response_and_feature_off(self):
        specs=[]
        for i in range(1,3):
            scope={"kind":"package-collection","collections":["industryMetrics"],"sectionIds":[],"sourceIds":["synthetic"],"epcUnitHash":str(i)*64}
            payload={"batch":{"batchId":f"batch-{i:03}","batchIndex":i,"totalBatches":2,"scope":scope},"header":{"same":True},"deterministicChecks":{},"packageSlice":{"industryMetrics":{"value":i}},"reportSections":[],"sourceEvidence":[{"id":"synthetic","excerpt":"synthetic"}]}
            prompt=_build_prompt_from_batch_payload(payload)
            specs.append(ReviewBatchSpec(batch_id=payload["batch"]["batchId"],batch_index=i,total_batches=2,scope=scope,context_payload=payload,prompt=prompt,prompt_char_length=len(prompt),prompt_sha256=sha256_text(prompt)))
        grouped=group_payload(specs)
        records=grouped["epcLosslessGroupedPreview"]["unitManifest"]
        doc={"schemaVersion":"1.1.0-epc-group-review","groupBatchId":grouped["batch"]["batchId"],"groupManifestHash":grouped["batch"]["scope"]["unitManifestHash"],"units":[{"originalBatchId":s.batch_id,"originalPromptSha256":s.prompt_sha256,"reviewedScope":{k:sorted(s.scope[k]) for k in ("sectionIds","collections","sourceIds")},"evidenceHashList":r["evidenceHashList"],"summary":"synthetic test only","findings":[]} for s,r in zip(specs,records)]}
        proof=strict_group_response(json.dumps(doc),grouped,specs)
        self.assertEqual(proof["unitCount"],2);self.assertFalse(proof["signingAllowed"])
        for mutation in ("omit-unit","duplicate-unit","wrong-unit","wrong-prompt","wrong-evidence","wrong-scope","wrong-manifest","unexpected-overall-pass","wrong-group"):
            d=copy.deepcopy(doc)
            if mutation=="omit-unit":d["units"].pop()
            elif mutation=="duplicate-unit":d["units"][1]=d["units"][0]
            elif mutation=="wrong-unit":d["units"][0]["originalBatchId"]="x"
            elif mutation=="wrong-prompt":d["units"][0]["originalPromptSha256"]="b"*64
            elif mutation=="wrong-evidence":d["units"][0]["evidenceHashList"]=[]
            elif mutation=="wrong-scope":d["units"][0]["reviewedScope"]["sourceIds"]=[]
            elif mutation=="wrong-manifest":d["groupManifestHash"]="b"*64
            elif mutation=="unexpected-overall-pass":d["ok"]=True
            elif mutation=="wrong-group":d["groupBatchId"]="wrong"
            with self.subTest(mutation=mutation),self.assertRaises(ValueError):strict_group_response(json.dumps(d),grouped,specs)
        for severity in ("P0","P1","P2"):
            d=copy.deepcopy(doc);f={k:"synthetic finding" for k in ("claim","file","jsonPointer","sourceLocation","expected","actual","difference","risk","remediation")};f.update(sourceIds=["synthetic"],severity=severity,disclosureLocation=None);d["units"][0]["findings"]=[f]
            self.assertEqual(strict_group_response(json.dumps(d),grouped,specs)["preliminarySeverityDecision"],"BLOCKED")
        with self.assertRaisesRegex(ValueError,"FEATURE_OFF"):prepare_grouped_transport(specs,"batch-001",1,1)
        with self.assertRaisesRegex(ValueError,"FEATURE_OFF"):authenticate_grouped_receipt(None,None,None,None,None,None)
