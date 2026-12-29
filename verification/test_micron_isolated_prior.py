import copy,unittest
from verification.canonical_prior import validate_isolated_terminal_review

class IsolatedPriorTerminalGateTests(unittest.TestCase):
    def fixture(self):
        # Synthetic gate shape only; never a transport or approval receipt.
        return {"reviewedReportHash":"","model":"gpt-6-luna","reviewProvider":"codex-primary",
          "deterministicStatus":"PASS","modelInvoked":True,"reviewFailureCode":None,
          "reviewExecution":{"completedBatches":33,"plannedBatches":33,"incompleteBatches":0,
          "unattemptedBatches":0,"newTransportCalls":3},"batches":[{} for _ in range(33)]}
    def test_complete_shape_only(self):
        self.assertEqual(len(validate_isolated_terminal_review(self.fixture())[1]),33)
    def test_partial_wrong_model_html_or_budget_rejected(self):
        for path,value in (("completedBatches",23),("plannedBatches",32),("incompleteBatches",1),
          ("unattemptedBatches",1),("newTransportCalls",6),("newTransportCalls",True),
          ("reviewedReportHash","html"),("model","other"),("modelInvoked",False),
          ("reviewProvider","other"),("deterministicStatus","BLOCKED"),
          ("reviewFailureCode","CODEX_REVIEW_BUDGET_STOP")):
            r=self.fixture()
            if path in r["reviewExecution"]:r["reviewExecution"][path]=value
            else:r[path]=value
            with self.subTest(path=path,value=value),self.assertRaises(ValueError):
                validate_isolated_terminal_review(r)
