import unittest,tempfile,copy
from pathlib import Path
from unittest.mock import patch,MagicMock
from verification import kinsus_scanned_context as c
from verification.evidence import extract_pdf_text
from verification.hashing import VERIFIER_CODE_FILES

class TestKinsusScannedContext(unittest.TestCase):
    def fixture(self):
        rows={}
        for dpi in (300,400):
            rows[(3,dpi)]=['無保留結論','核閱工作之範圍明顯小於查核工作之範圍','故無法表示查核意見']
            rows[(4,dpi)]=['中華民國一一五年十月三十日']
            rows[(9,dpi)]=['營業活動之淨現金流入(出) 7,446,436 4,434,252']
        return rows,[['一一五年','前三季'],['一一四年','前三季']]
    def test_two_dpi_true_and_negative_money_or_sign(self):
        rows,years=self.fixture();self.assertTrue(c.validate_scanned_projection(rows,years))
        for replacement in ('7,446,435 4,434,252','(7,446,436) 4,434,252','4,434,252 7,446,436'):
            bad=copy.deepcopy(rows);bad[(9,400)]=['營業活動之淨現金流入(出) '+replacement]
            with self.assertRaisesRegex(ValueError,'KINSUS_SCAN_OCF_DUAL_AGREEMENT'):c.validate_scanned_projection(bad,years)
    def test_false_qualification_and_missing_audit_scope_rejected(self):
        rows,years=self.fixture()
        for text in ('保留結論','無保留結論；完全查核意見'):
            bad=copy.deepcopy(rows);bad[(3,300)]=[text]
            with self.assertRaisesRegex(ValueError,'KINSUS_SCAN_REVIEW_SCOPE'):c.validate_scanned_projection(bad,years)
    def test_wrong_period_or_missing_page_rejected(self):
        rows,years=self.fixture()
        with self.assertRaisesRegex(ValueError,'KINSUS_SCAN_PERIOD_HEADER'):c.validate_scanned_projection(rows,[['一一六年','前三季'],years[1]])
        with self.assertRaisesRegex(ValueError,'KINSUS_SCAN_PERIOD_QUARTERS'):c.validate_scanned_projection(rows,[['一一五年','全年'],years[1]])
        rows.pop((4,400))
        with self.assertRaisesRegex(ValueError,'KINSUS_SCAN_PAGE_COVERAGE'):c.validate_scanned_projection(rows,years)
    def test_raw_and_assets_fail_closed(self):
        with self.assertRaisesRegex(ValueError,'KINSUS_SCAN_RAW_HASH'):c.scanned_pages(b'wrong')
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(ValueError,'KINSUS_SCAN_OCR_ASSET_HASH'):c._assets(d)
    def test_only_exact_raw_pdf_calls_scanned_excerpt(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'e.pdf';p.write_bytes(b'not actual PDF')
            native=MagicMock();native.pages=[MagicMock()];native.pages[0].extract_text.return_value='native'
            with patch('verification.evidence.PdfReader',return_value=native),patch('verification.kinsus_scanned_context.scanned_excerpt') as call:
                self.assertIn('native',extract_pdf_text(p));call.assert_not_called()
            with patch('verification.evidence.PdfReader',return_value=native),patch.object(c,'RAW_SHA256',c.sha(p.read_bytes())),patch('verification.kinsus_scanned_context.scanned_excerpt',return_value={1:'explicit OCR'}):
                with self.assertRaisesRegex(ValueError,'KINSUS_SCAN_NATIVE_TEXT_DISAGREEMENT'):extract_pdf_text(p)
                native.pages[0].extract_text.return_value=''
                self.assertIn('explicit OCR',extract_pdf_text(p))
    def test_code_hash_closure(self):
        self.assertIn('verification/kinsus_scanned_context.py',VERIFIER_CODE_FILES)

if __name__=='__main__':unittest.main()
