import unittest
from .kinsus_scanned_income import agree_rows,period_columns,scanned_income_statement,check_financial_projection,SOURCES

class ScannedIncomeTests(unittest.TestCase):
    sid='kinsus-3189-official-2025fy'
    def fixture(self):
        ls=['4000 10,000 100 8,000 100','5900 3,000 30 2,000 25','6900 1,000 10 1,000 12','7900 1,200 12 1,100 13','7950 (100) 1 (100) 1','8200 1,100 11 1,000 12','營業外收入及支出合計 200 2 100 1']
        # Core annual line values need grouped original monetary tokens. Use
        # synthetic large amounts to disambiguate adjacent percentage tokens.
        ls=[x.replace('1,200','12,000').replace('1,100','11,000').replace('(100)','(1,000)').replace(' 200 2 100 1',' 2,000 2 1,000 1').replace('6900 1,000 10 1,000 12','6900 10,000 10 10,000 12').replace('8200 11,000 11 1,000 12','8200 11,000 11 10,000 12') for x in ls]
        ls += ['8610 3,000 3 2,000 2','8620 8,000 8 8,000 8']
        return {300:(ls,'a'*64),400:(list(ls),'b'*64)}
    def test_true_annual_operating_vs_net(self):
        rows=agree_rows(self.sid,self.fixture());self.assertEqual(rows['6900']['amounts'],(10000,10000));self.assertEqual(rows['8200']['amounts'],(11000,10000)); self.assertEqual(period_columns(self.sid),['2025FY','2024FY'])
    def test_missing_or_wrong_order_or_sign_rejected(self):
        for altered in ('6900 99,000 10 10,000 12','6900 (10,000) 10 10,000 12','6900 incomplete','6900 10,000 10 10,000 12\n6900 10,000 10 10,000 12'):
            reads=self.fixture(); reads[400][0][2]=altered
            if '\n' in altered: reads[400][0][2:3]=altered.split('\n')
            with self.assertRaises(ValueError):agree_rows(self.sid,reads)
    def test_duplicate_images_rejected(self):
        reads=self.fixture(); reads[400]=(reads[400][0],reads[300][1])
        with self.assertRaisesRegex(ValueError,'INDEPENDENT_IMAGES'):agree_rows(self.sid,reads)
    def test_wrong_bridge_rejected_even_if_ocr_agrees(self):
        reads=self.fixture();reads[300][0][5]=reads[400][0][5]='8200 10,000 11 10,000 12'
        with self.assertRaisesRegex(ValueError,'PARENT_BRIDGE_AMOUNT'):agree_rows(self.sid,reads)
    def test_unlisted_source_wrong_raw_rejected(self):
        for sid in ('private-broker',self.sid):
            with self.assertRaises(ValueError):scanned_income_statement(sid,b'not a pinned PDF')
    def test_interim_column_identity(self):
        self.assertEqual(period_columns('kinsus-3189-official-2026q3'),['2026Q3','2025Q3','2026YTDQ3','2025YTDQ3'])
    def test_missing_nonop_derives_only_from_two_original_statutory_rows(self):
        reads=self.fixture()
        for dpi in reads:reads[dpi][0][6]='unreadable nonoperating aggregate'
        result=agree_rows(self.sid,reads);self.assertEqual(result['NONOP']['amounts'],(2000,1000));self.assertEqual(result['NONOP']['derivedFrom'],'7900-6900')
        reads=self.fixture()
        for dpi in reads:reads[dpi][0][4]='7950 (2,000) 1 (1,000) 1'
        with self.assertRaisesRegex(ValueError,'STATUTORY_BRIDGE_AMOUNT'):agree_rows(self.sid,reads)
    def test_source_coverage_and_inclusive_one_percent_tolerance(self):
        p={'company':{'slug':'kinsus-3189','ticker':'3189'},'sources':[{'id':sid,'coveredPeriods':period_columns(sid)} for sid in SOURCES]}
        vals={'4000':10000,'5900':3000,'6900':1000,'7900':1200,'7950':-100,'8200':1100,'8610':700,'8620':400,'NONOP':200}
        statements={sid:{period:dict(vals) for period in period_columns(sid)} for sid in SOURCES}
        row={'currency':'TWD','scale':'million','sourceIds':[self.sid],'period':'2025FY','revenue':10,'grossProfit':3,'operatingIncome':1,'netIncome':.7}
        eq={**row,'nonOperatingNet':.2,'pretaxIncome':1.2,'incomeTax':.1,'netIncomeAttributable':.7}
        p['actuals']=[row];p['earningsQuality']={'periods':[eq]};self.assertTrue(all(x['exact'] for x in check_financial_projection(p,statements)))
        row['revenue']=10.1;self.assertFalse(all(x['exact'] for x in check_financial_projection(p,statements)))
        for invalid in (10.1001,-10,0):
            row['revenue']=invalid
            with self.assertRaisesRegex(ValueError,'ACTUAL_AMOUNT_MISMATCH'):check_financial_projection(p,statements)
        row['revenue']=10;row['netIncome']=1.1
        with self.assertRaisesRegex(ValueError,'ACTUAL_AMOUNT_MISMATCH'):check_financial_projection(p,statements)
        row['netIncome']=.7;row['period']='2024YTDQ2'
        with self.assertRaisesRegex(ValueError,'PERIOD_UNBOUND'):check_financial_projection(p,statements)

    def test_projection_tax_sign_legend_preserves_both_expense_and_benefit(self):
        from unittest.mock import patch
        # The statutory row is a signed adjustment, not the expense amount.
        # Synthetic data demonstrate both signs; never change raw row signs.
        sid=self.sid; digest,page,_=SOURCES[sid]
        rows={'7950':{'label':'Income tax expense/benefit','amounts':(-1000,500)},'7900':{'label':'Pretax profit/loss','amounts':(12000,-1000)},'8200':{'label':'Consolidated net income/loss','amounts':(11000,-500)}}
        with patch('verification.kinsus_scanned_income.sha',return_value=digest), patch('verification.kinsus_scanned_income._assets',return_value='fixture'), patch('verification.kinsus_scanned_income._extract',return_value=rows):
            text,pno,vals=scanned_income_statement(sid,b'fixture')
        self.assertIn('canonical incomeTax is the opposite sign (positive tax expense, negative tax benefit)',text)
        self.assertIn('7900 - canonical incomeTax = 8200',text)
        self.assertIn('7950 Income tax expense/benefit: -1000,500',text)
        self.assertEqual(pno,page)
        for value in vals.values():
            self.assertEqual(value['7900']-(-value['7950']),value['8200'])
