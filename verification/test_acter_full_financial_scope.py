import unittest
from .generic_review_context import _acter_statement_proof


class ActerFullStatementScopeTests(unittest.TestCase):
    def test_same_period_original_cells_and_basic_eps(self):
        # Synthetic fixture deliberately small but exact column layout; no user sources.
        income='''[Page 8]
Acter
合併綜合損益表
Year
單位：新台幣千元
114年度 113年度
金額 ％ 金額 ％
10,000 100 8,000 100
營業成本
營業毛利 4,000 40 3,000 38
營業淨利 3,000 30 2,000 25
(100) - 100 1
稅前淨利 2,900 29 2,100 26
7950 減：所得稅費用 400 4 400 5
本期淨利 2,500 25 1,700 21
8610 母公司業主 2,000 20 1,500 19
8620 非控制權益 500 5 200 2
9750 基本每股盈餘(單位：新台幣元) 2.00 1.50
[Page 50]
基本每股盈餘：
114年度 113年度
歸屬於本公司普通股權益持有人之本期淨利 $ 2,000 1,500
普通股加權平均流通在外股數(基本) 1,000 1,000
基本每股盈餘(元) $ 2.00 1.50
'''
        eq=dict(revenue=10,operatingIncome=3,nonOperatingNet=-.1,pretaxIncome=2.9,incomeTax=.4,netIncomeAttributable=2,weightedAverageShares=1,reportedEps=2)
        excerpt,values=_acter_statement_proof({'excerpt':income},8,50,0,2025,False,eq,4000)
        self.assertEqual(values['nonOperatingNet'],-100)
        self.assertEqual(values['netIncomeAttributable'],2000)
        self.assertIn('[Page 50]',excerpt)
        for text,col,year,e,gross in [
            (income.replace('合併綜合損益表','合併現金流量表'),0,2025,eq,4000),
            (income,1,2025,eq,4000),
            (income,0,2024,eq,4000),
            (income,0,2025,{**eq,'nonOperatingNet':.1},4000),
            (income,0,2025,eq,3000),
            (income,0,2025,{**eq,'weightedAverageShares':2},4000),
            (income,0,2025,{**eq,'reportedEps':1.5},4000),
            (income.replace('2,000 20 1,500 19','1,900 20 1,500 19'),0,2025,eq,4000),
        ]:
            with self.assertRaises((ValueError,KeyError,StopIteration,IndexError)):
                _acter_statement_proof({'excerpt':text},8,50,col,year,False,e,gross)
