import copy
import unittest
from verification.canonical_prior import validate_micron_commitment_revision, MICRON_REMARKS_SHA

class MicronCommitmentRevisionTests(unittest.TestCase):
    def fixture(self):
        p={"company":{"slug":"mu","ticker":"MU","market":"NASDAQ"},
           "dashboard":{"usFiscalResearch":{"scope":"US-GAAP-fiscal-quarters",
             "issuerFacts":{"period":"2027Q1","currency":"USD","amountScale":"million",
             "sca":{"cashCommitmentsApprox":41000,"signed":29}},
             "sourceIds":["micron-fy27q1-remarks"]}},
           "sources":[{"id":"micron-fy27q1-remarks","evidenceClass":"official","publishedDate":"2026-12-17",
           "url":"https://s25.q4cdn.com/621799436/files/doc_financials/2027/q1/Q1FY27-Prepared-Remarks.pdf",
           "notes":"Original PDF SHA-256 "+MICRON_REMARKS_SHA}]}
        c=copy.deepcopy(p)
        sca=c["dashboard"]["usFiscalResearch"]["issuerFacts"]["sca"]
        sca["financialCommitmentsApprox"]=sca.pop("cashCommitmentsApprox")
        return p,c

    def test_exact_semantic_field_only(self):
        p,c=self.fixture()
        a,b=validate_micron_commitment_revision(p,c)
        self.assertNotEqual(a,b)

    def test_changed_value_extra_fields_wrong_source_or_issuer_reject(self):
        for mutation in ("amount","extra","pin","issuer","date","unit"):
            p,c=self.fixture()
            if mutation=="amount":c["dashboard"]["usFiscalResearch"]["issuerFacts"]["sca"]["financialCommitmentsApprox"]=40999
            elif mutation=="extra":c["dashboard"]["usFiscalResearch"]["issuerFacts"]["sca"]["syntheticCashAmount"]=40000
            elif mutation=="pin":p["sources"][0]["notes"]="wrong"
            elif mutation=="issuer":p["company"]["ticker"]="OTHER"
            elif mutation=="date":p["sources"][0]["publishedDate"]="2026-12-18"
            elif mutation=="unit":p["dashboard"]["usFiscalResearch"]["issuerFacts"]["amountScale"]="thousand"
            with self.subTest(mutation=mutation),self.assertRaises(ValueError):
                validate_micron_commitment_revision(p,c)

class MicronDirectMethodRevisionTests(unittest.TestCase):
    def fixture(self):
        from verification.canonical_prior import (MICRON_DIRECT_METHOD_ROWS,
            MICRON_ORIGINAL_GENERIC_METHOD,MICRON_DIRECT_ANNUAL_METHOD,MICRON_DIRECT_QUARTER_METHOD)
        from verification.test_micron_history_precision import HistoryPrecisionTests
        case=HistoryPrecisionTests();case.setUp()
        p,c=MicronCommitmentRevisionTests().fixture()
        p['actuals']=copy.deepcopy(case.p['actuals'])
        p['sources']+=copy.deepcopy(case.p['sources'])
        rows={x['period']:x for x in p['actuals']}
        order=['2026Q1','2026Q4','2027Q1','2023Q1','2023Q2','2023Q3','2023Q4',
          '2024Q1','2024Q2','2024Q3','2024Q4','2025Q1','2025Q2','2025Q3','2025Q4',
          '2026Q2','2026Q3','2023FY','2024FY','2025FY','2026FY']
        p['claims']=[]
        for per in order:
            cid='mu-'+per.lower()+'-issuer';rows[per]['claimIds']=[cid]
            p['claims'].append(dict(id=cid,evidenceClass='official',sourceIds=rows[per]['sourceIds'],
              text='SYNTHETIC public-pin test claim',method=MICRON_ORIGINAL_GENERIC_METHOD))
        c=copy.deepcopy(p)
        sca=c['dashboard']['usFiscalResearch']['issuerFacts']['sca']
        sca['financialCommitmentsApprox']=sca.pop('cashCommitmentsApprox')
        for idx,per in MICRON_DIRECT_METHOD_ROWS.items():
            c['claims'][idx]['method']=MICRON_DIRECT_ANNUAL_METHOD if per.endswith('FY') else MICRON_DIRECT_QUARTER_METHOD
        return p,c

    def test_exact_methods_and_true_q4_stays_unchanged(self):
        from verification.canonical_prior import validate_micron_source_methods_revision
        p,c=self.fixture();a,b=validate_micron_source_methods_revision(p,c)
        self.assertNotEqual(a,b)
        self.assertEqual(len([i for i,(x,y) in enumerate(zip(p['claims'],c['claims'])) if x!=y]),15)
        for i in (6,10,14):self.assertEqual(p['claims'][i],c['claims'][i])

    def test_mismatched_source_or_unapproved_change_rejected(self):
        from verification.canonical_prior import validate_micron_source_methods_revision
        for mutation in ('numeric','q4','text','locator','source','missing_method'):
            p,c=self.fixture()
            if mutation=='numeric':c['actuals'][0]['eps']+=1
            elif mutation=='q4':c['claims'][6]['method']='incorrect'
            elif mutation=='text':c['claims'][11]['text']='changed'
            elif mutation=='locator':
                r=next(x for x in p['actuals'] if x['period']=='2025Q1')
                r['epsCalculation']['numerator']['location']='fake'
            elif mutation=='source':p['claims'][11]['sourceIds']=['wrong']
            elif mutation=='missing_method':c['claims'][11]['method']=p['claims'][11]['method']
            with self.subTest(mutation=mutation),self.assertRaises((ValueError,KeyError)):
                validate_micron_source_methods_revision(p,c)
