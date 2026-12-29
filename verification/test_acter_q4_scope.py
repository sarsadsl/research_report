import unittest
from .generic_review_context import _acter_q4_income_statement_evidence


class ActerQ4ScopeTest(unittest.TestCase):
    def test_each_source_keeps_its_own_statement_page(self):
        ytd='acter-5536-acter-2025q3'
        for year,total,ytd_values,revenue in [
            (2024,30253853,'11,041,635 100 7,620,525 100 30,505,540 100 20,756,843 100',9497.010),
            (2025,41481912,'11,041,635 100 7,620,525 100 30,505,540 100 20,756,843 100',10976.372),
        ]:
            with self.subTest(year=year):
                fy=f'acter-5536-acter-{year}fy'
                row={'period':f'{year}Q4','sourceIds':[fy,ytd],'revenue':revenue}
                bridge={'sourceIds':[fy,ytd],'method':f'{fy} PDF p.8 FY minus {ytd} PDF p.6; end equity p.7'}
                e={fy:{'excerpt':f'[Page 8]\n合併綜合損益表\n{total:,} 100 10 100\n營業成本'},ytd:{'excerpt':f'[Page 6]\n合併綜合損益表\n{ytd_values}\n營業成本\n[Page 8]\n合併現金流量表'}}
                got=_acter_q4_income_statement_evidence(row,bridge,e)
                self.assertEqual(got[fy]['citedPdfPages'],[8])
                self.assertEqual(got[ytd]['citedPdfPages'],[6])
                self.assertNotIn('現金流量表',got[ytd]['excerpt'])
                for rr,bb,ee in [
                    ({**row,'revenue':revenue+1},bridge,e),
                    (row,{**bridge,'method':bridge['method'].replace('2025q3 PDF p.6','2025q3 PDF p.8')},e),
                    (row,bridge,{**e,ytd:{'excerpt':'[Page 6]\n合併現金流量表'}}),
                    ({**row,'sourceIds':[]},bridge,e),
                    (row,{**bridge,'sourceIds':[fy]},e),
                    (row,{**bridge,'method':bridge['method']+f'; {ytd} PDF p.8'},e),
                    ({**row,'period':'2023Q4'},bridge,e),
                ]:
                    with self.assertRaises((ValueError,KeyError,StopIteration)):
                        _acter_q4_income_statement_evidence(rr,bb,ee)
