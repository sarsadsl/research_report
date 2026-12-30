"""Synthetic evidence plumbing regression; not a real raw receipt or signature.
Actual raw-file replay is executed separately with authorized original evidence.
"""
import unittest
from .epc_monthly_reference import *
from .recompute import recompute_monthly_revenue_checks
from .hashing import sha256_text,sha256_canonical

def fixture():
    values=[3497783,3000867,5657321,5003537,4224927,5668181,6734408,7776731,10094434,7070362,8509211,9501077]
    claim_text=("2025Q4月營收公告10/11/12月自結合計250.80650億元（25,080,650千元），法定財報全年774.84652億元（77,484,652千元）減前三季516.23496億元（51,623,496千元）所得第四季258.61156億元（25,861,156千元）；法定值較原月公告加總高7.80506億元（780,506千元，以法定第四季為分母3.018063%）。"
                "2026/3/13正式年報公告後，財報金額與原月報不同，以正式財報為準進行季／年度獲利分析；月營收僅作公告時點的自結參考，原值與差異分列保留，不強制配平。差異原因未經官方直接證實，未查得另行更正原月營收的公告。2025年前9月月公告累計516.58189億元、全年767.38839億元。")
    source_ids=list(MONTHS.values())+[FY,YTD,ISSUER,BOARD]
    src=[]
    for sid in source_ids:
        covered=["2025FY"] if sid==BOARD else ["2024FY","2025FY"] if sid==FY else ["2025YTDQ3"] if sid==YTD else [f"2025-{n:02}" for n in range(1,13)] if sid==ISSUER else [f"2025-{next(n for n,k in MONTHS.items() if k==sid):02}"]
        src.append({"id":sid,"url":PINS[sid][0],"notes":PINS[sid][1],"evidenceClass":"official","coveredPeriods":covered,**({"publishedDate":"2026-03-13"} if sid==BOARD else {})})
    months=[{"id":str(n),"year":2025,"month":n,"revenue":v,"currency":"TWD","scale":"thousand","evidenceClass":"official","sourceIds":[MONTHS.get(n,ISSUER)]} for n,v in enumerate(values,1)]
    def act(period,val,q,ids,ev="official"):
        return {"id":period,"period":period,"fiscalYear":2025,"quarter":q,"revenue":val,"currency":"TWD","scale":"million","sourceIds":ids,"evidenceClass":ev,"claimIds":["q4-bridge"] if q==4 else []}
    rows=[act("2025FY",77484.652,None,[FY]),act("2025Q1",12074.965,1,[YTD]),act("2025Q2",15036.288,2,[YTD]),act("2025Q3",24512.243,3,[YTD]),act("2025Q4",25861.156,4,[FY,YTD],"research_inference")]
    pkg={"schemaVersion":"1.1.0","company":{"slug":"lk-6139","ticker":"6139"},"asOfDate":"2026-12-30","sources":src,"monthlyRevenue":months,"actuals":rows,"claims":[{"id":CLAIM,"text":claim_text,"evidenceClass":"research_inference","sourceIds":source_ids,"method":"p.9 p.6"},{"id":"q4-bridge","method":"全年9M同口徑","sourceIds":[FY,YTD]}]}
    texts={FY:"[Page 9]\n單位：新台幣仟元\n4000 營業收入 六、26 $ 77,484,652 100 $ 65,089,892 100\n",YTD:"[Page 6]\n單位：新台幣仟元\n4000 營業收入 六、26 $ 24,512,243 100 $ 16,408,508 100 $ 51,623,496 100 $ 54,371,285 100\n",ISSUER:"\n".join(f"{n}月{v:,}.0%" for n,v in enumerate(values,1)),BOARD:"6139\n事實發生日115/03/13\n114/01/01~114/12/31\n4.1月1日累計至本期止營業收入(仟元):77,484,652"}
    texts.update({sid:f"6139亞翔{values[n-1]:,}123" for n,sid in MONTHS.items()})
    ev={"internalExcerpts":{},"checks":[],"publicSourceRecords":[],"missingRequiredSources":[]}
    for s in src:
        sid=s["id"];h=PINS[sid][1];th=sha256_text(texts[sid]);ev["internalExcerpts"][sid]={"evidenceClass":"official","restricted":False,"fileSha256":h,"textSha256":th,"excerpt":texts[sid]}
        ev["checks"].append({"id":"source.evidence."+sid,"status":"PASS","sha256":h})
        ev["publicSourceRecords"].append({"sourceId":sid,"evidenceClass":"official","restricted":False,"hasLocalEvidenceFile":True,"nodeSha256":sha256_canonical(s),"status":"PASS","fileSha256":h,"textSha256":th})
    return pkg,ev

def check(pkg,ev):
    return next(r for r in recompute_monthly_revenue_checks(pkg,ev) if r["id"].endswith(".2025Q4"))

class MonthlyReferenceTest(unittest.TestCase):
    def test_distinct_bases_warning_not_equality(self):
        pkg,ev=fixture();r=check(pkg,ev)
        self.assertEqual(r["status"],STATUS);self.assertEqual(r["diff"],3.018063);self.assertEqual(r["tolerance"],1)
    def test_platform_compensated_sum_does_not_change_exact_source_values(self):
        import builtins,math
        from unittest.mock import patch
        from decimal import Decimal
        def compensated(values,start=0):
            values=list(values)
            return math.fsum([start,*values]) if values and all(isinstance(v,float) for v in values) and not isinstance(start,Decimal) else builtins.sum(values,start)
        p,e=fixture()
        # Python 3.12 gives this compensated sum for converted binary floats.
        self.assertEqual(compensated([7070.362,8509.211,9501.077]),25080.649999999998)
        with patch("verification.recompute.sum",compensated,create=True):
            r=check(p,e)
        self.assertEqual((r["status"],r["expected"],r["actual"],r["diff"],r["tolerance"]),(STATUS,25080.65,25861.156,3.018063,1))
    def test_fail_closed_mutations(self):
        def mutate_text(p,e):p["claims"][0]["text"]+=" 已確認差異源自合資公司。"
        def mutate_disclosure(p,e):p["claims"][0]["text"]=p["claims"][0]["text"].replace("以正式財報為準","以月營收為準")
        def mutate_excerpt(p,e):e["internalExcerpts"][FY]["excerpt"]=e["internalExcerpts"][FY]["excerpt"].replace("77,484,652","77,484,653")
        def mutate_missing(p,e):e["missingRequiredSources"].append(BOARD)
        tests=[lambda p,e:p["company"].update(slug="other"),lambda p,e:p["company"].update(ticker="9999"),lambda p,e:p["actuals"][-1].update(evidenceClass="official"),lambda p,e:p["actuals"][-1].update(revenue=25861.157),lambda p,e:p["actuals"][-1].update(scale="thousand"),lambda p,e:p["monthlyRevenue"][-1].update(revenue=9501078),lambda p,e:p["monthlyRevenue"][-1].update(sourceIds=[MONTHS[11]]),lambda p,e:p["sources"][-1].update(publishedDate="2026-03-14"),lambda p,e:p["sources"][-1].update(url="https://example.invalid"),lambda p,e:p["claims"][0]["sourceIds"].remove(BOARD),lambda p,e:e["internalExcerpts"].pop(BOARD),lambda p,e:e["publicSourceRecords"][-1].update(status="NOT_VERIFIED"),mutate_excerpt,mutate_missing,mutate_text,mutate_disclosure]
        for i,mut in enumerate(tests):
            with self.subTest(i=i):
                p,e=fixture();mut(p,e);self.assertNotEqual(check(p,e)["status"],STATUS)
    def test_v1_retains_block_and_direct_same_basis(self):
        p,e=fixture();p["schemaVersion"]="1.0.0";self.assertEqual(check(p,e)["status"],"BLOCKED")
        p,e=fixture();p["actuals"][-1]["evidenceClass"]="official";self.assertEqual(check(p,e)["status"],"BLOCKED")
class LkFinancialScopeTest(unittest.TestCase):
    def test_exact_period_income_statement_not_coincidental_amount(self):
        from .epc_lk_financial_scope import statement
        text="單位：新台幣仟元\n4000 營業收入 六、26 $ 77,484,652 100 $ 65,089,892 100\n亞翔工程股份有限公司及子公司\n合併綜合損益表\n114年度 113年度"
        self.assertEqual(statement({9:text},"2025FY",77484.652),9)
        for raw,period,rev in ((text,"2024FY",77484.652),(text,"2025FY",77484.653),(text.replace("仟元","百萬元"),"2025FY",77484.652),(text.replace("亞翔工程股份有限公司","其他公司"),"2025FY",77484.652)):
            with self.assertRaises(ValueError):statement({9:raw},period,rev)
        with self.assertRaises(ValueError):statement({9:text,10:text},"2025FY",77484.652)
    def test_eps_note_exact_three_values_and_unique_original(self):
        from .epc_lk_financial_scope import note
        text="基本每股盈餘\n普通股股東淨利 $ 7,144,970 234,211 $ 30.51"
        self.assertEqual(note({58:text},7144.97,234.211,30.51),58)
        for raw,a,d,e in ((text,7144.971,234.211,30.51),(text,7144.97,234.212,30.51),(text,7144.97,234.211,30.52),(text.replace("基本每股盈餘","其他說明"),7144.97,234.211,30.51)):
            with self.assertRaises(ValueError):note({58:raw},a,d,e)
        with self.assertRaises(ValueError):note({58:text,59:text},7144.97,234.211,30.51)
if __name__=="__main__":unittest.main()
