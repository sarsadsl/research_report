import copy,unittest
from verification.epc_broker_coverage import project

class CoverageProjectionTests(unittest.TestCase):
    def setUp(self):
        self.rows=[dict(documentSha256=f'{i:064x}',publisherKeyHash=f'{i%2:064x}',reportDate=f'2025-01-{i+1:02d}',directCompany=i!=0) for i in range(5)]
    def test_aggregate(self):
        p=project(self.rows)
        self.assertEqual((p['validReports'],p['directCompanyReports'],p['distinctInstitutions']),(5,4,2))
        self.assertTrue(p['countedAsResearchFloor'])
        self.assertFalse(any(x['documentSha256'] in str(p) for x in self.rows))
    def test_under_floor(self):
        with self.assertRaises(ValueError):project(self.rows[:4])
    def test_duplicate(self):
        rows=copy.deepcopy(self.rows);rows[-1]['documentSha256']=rows[0]['documentSha256']
        with self.assertRaises(ValueError):project(rows)
    def test_no_direct(self):
        rows=copy.deepcopy(self.rows)
        for x in rows:x['directCompany']=False
        with self.assertRaises(ValueError):project(rows)
