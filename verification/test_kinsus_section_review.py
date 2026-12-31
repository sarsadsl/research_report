import copy
import unittest
from verification.kinsus_section_review import bind_formal_eq_section
from verification.gemini_review import GeminiReviewError

SID="issuer-quarter"
MONTH="kinsus-3189-official-month-history-twse-2025-01"
SEC={"id":"kinsus-3189-section-3","type":"bridge","payloadRefs":["earningsQuality","claims"]}
HTML='<section class="page slide" data-page="5"><table><tr><td>2025FY</td><td>1</td></tr></table></section><section class="page" data-page="6"><section>EARNINGS QUALITY 7950</section></section><section class="page" data-page="11"><ul><li>2025FY statutory amount</li></ul></section>'
class SectionEvidence(unittest.TestCase):
 def setUp(self):
  self.pkg={"sections":[SEC],"sources":[{"id":SID},{"id":MONTH}],"claims":[{"id":"claim-1"}],"earningsQuality":{"periods":[{"period":"2025FY","sourceIds":[SID],"claimIds":["claim-1"],"revenue":1}]}}
  self.payload={"batch":{"scope":{"sectionIds":[SEC["id"]],"sourceIds":[SID]}},"packageSlice":{},"reportSections":[{**SEC,"sourceIds":[SID,MONTH]}],"sourceEvidence":[{"id":SID,"excerpt":"original exact"}]}
 def test_actual_authored_and_raw(self):
  old=copy.deepcopy(self.payload);z=bind_formal_eq_section(self.payload,self.pkg,HTML);self.assertEqual(self.payload,old);self.assertEqual(z["sourceEvidence"],old["sourceEvidence"]);p=z["sectionCanonicalEarningsRows"];self.assertEqual(len(p["rows"]),1);self.assertEqual(p["rows"][0][-1],[0]);self.assertEqual(p["renderedPage5Rows"],["2025FY 1"]);self.assertEqual(p["renderedPage11Rows"],["2025FY statutory amount"])
 def test_monthly_metadata_only(self):
  self.payload["batch"]["scope"]["sourceIds"]=[MONTH];self.payload["sourceEvidence"]=[{"id":MONTH}];p=bind_formal_eq_section(self.payload,self.pkg,HTML)["sectionCanonicalEarningsRows"];self.assertEqual(p["rows"],[]);self.assertIn("monthly sources do not establish statutory EQ",p["scopeNote"])
 def test_missing_raw(self):
  self.payload["sourceEvidence"]=[];self.assertRaises(GeminiReviewError,bind_formal_eq_section,self.payload,self.pkg,HTML)
 def test_wrong_claim(self):
  self.pkg["earningsQuality"]["periods"][0]["claimIds"]=["wrong"];self.assertRaises(GeminiReviewError,bind_formal_eq_section,self.payload,self.pkg,HTML)
 def test_wrong_section(self):
  self.payload["reportSections"][0]["id"]="wrong";self.assertRaises(GeminiReviewError,bind_formal_eq_section,self.payload,self.pkg,HTML)
 def test_missing_page(self):
  self.assertRaises(GeminiReviewError,bind_formal_eq_section,self.payload,self.pkg,HTML.replace('data-page="6"','data-page="7"'))
 def test_ambiguous_section(self):
  self.pkg["sections"].append(SEC);self.assertRaises(GeminiReviewError,bind_formal_eq_section,self.payload,self.pkg,HTML)
 def test_wrong_source_metadata(self):
  self.pkg["earningsQuality"]["periods"]=[];self.assertRaises(GeminiReviewError,bind_formal_eq_section,self.payload,self.pkg,HTML)
 def test_duplicate_evidence(self):
  self.payload["sourceEvidence"]*=2;self.assertRaises(GeminiReviewError,bind_formal_eq_section,self.payload,self.pkg,HTML)
