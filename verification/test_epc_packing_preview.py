import unittest,copy
from .epc_packing_preview import group_payload,verify_group,diagnose_lossless_packing
from .gemini_review import ReviewBatchSpec,_build_prompt_from_batch_payload
from .hashing import sha256_text

class LosslessPackingTests(unittest.TestCase):
    def test_exact_reconstruction_and_mutations(self):
        specs=[]
        for i in range(1,4):
            scope={"kind":"package-collection","collections":["industryMetrics"],"sectionIds":[],"sourceIds":["synthetic-official"],"epcUnitHash":str(i)*64}
            p={"batch":{"batchId":f"batch-{i:03}","batchIndex":i,"totalBatches":3,"scope":scope},"header":{"synthetic":"same"},"deterministicChecks":{},"packageSlice":{"industryMetrics":{"value":i}},"reportSections":[],"sourceEvidence":[{"id":"synthetic-official","fileSha256":"a"*64,"excerpt":"synthetic evidence"}]}
            prompt=_build_prompt_from_batch_payload(p)
            specs.append(ReviewBatchSpec(batch_id=p["batch"]["batchId"],batch_index=i,total_batches=3,scope=scope,context_payload=p,prompt=prompt,prompt_char_length=len(prompt),prompt_sha256=sha256_text(prompt)))
        payload=group_payload(specs)
        self.assertTrue(verify_group(payload,specs))
        self.assertEqual(len(payload["epcLosslessGroupedPreview"]["rawEvidenceByExactHash"]),1)
        self.assertEqual(diagnose_lossless_packing(specs)["savedPrompts"],2)
        for mutation in ("omit-unit","change-data","omit-evidence","change-source","wrong-header","wrong-scope","wrong-prompt"):
            x=copy.deepcopy(payload);z=x["epcLosslessGroupedPreview"]
            if mutation=="omit-unit":z["unitManifest"].pop()
            elif mutation=="change-data":z["unitManifest"][0]["data"]["packageSlice"]["industryMetrics"]["value"]=9
            elif mutation=="omit-evidence":z["rawEvidenceByExactHash"].clear()
            elif mutation=="change-source":next(iter(z["rawEvidenceByExactHash"].values()))["excerpt"]="altered"
            elif mutation=="wrong-header":x["header"]["synthetic"]="wrong"
            elif mutation=="wrong-scope":x["batch"]["scope"]["sourceIds"]=[]
            elif mutation=="wrong-prompt":z["unitManifest"][0]["originalPromptSha256"]="b"*64
            with self.subTest(mutation=mutation),self.assertRaises(ValueError):verify_group(x,specs)
