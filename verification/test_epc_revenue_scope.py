import unittest, copy
from .epc_revenue_scope import quarter_scope,narrow_revenue_statement
from .hashing import sha256_text

class EpcRevenueScopeTests(unittest.TestCase):
    def test_original_period_and_row_and_coverage(self):
        # Synthetic original consolidated statement, not a real report result.
        sid="official-q1";month_ids=["m1","m2","m3"];digest="a"*64
        excerpt="[Page 6]\n\u6f22\u5510\u96c6\u6210 TEST\n\u5408\u4f75\u7d9c\u5408\u640d\u76ca\u8868\nperiod\n\u65b0\u53f0\u5e63\u5343\u5143\n115\u5e741\u6708\u81f33\u6708 114\u5e741\u6708\u81f33\u6708\nheader\nrevenue\n\u71df\u696d\u6536\u5165\u6de8\u984d 12,000 100 10,000 100\n\u71df\u696d\u6210\u672c\nother\n"
        row={"period":"2026Q1","fiscalYear":2026,"quarter":1,"sourceIds":[sid],"currency":"TWD","scale":"million","evidenceClass":"official","revenue":12}
        package={"company":{"slug":"uis-2404","ticker":"2404"},"actuals":[row],"sources":[{"id":x,"notes":digest,"evidenceClass":"official"} for x in [sid,*month_ids]],"monthlyRevenue":[{"year":2026,"month":i,"currency":"TWD","scale":"thousand","evidenceClass":"official","revenue":4000,"sourceIds":[m]} for i,m in enumerate(month_ids,1)]}
        ev={x:{"id":x,"fileSha256":digest,"evidenceClass":"official","citedPdfPages":[],"excerpt":"synthetic monthly row"} for x in month_ids}
        ev[sid]={"id":sid,"fileSha256":digest,"evidenceClass":"official","excerpt":excerpt,"citedPdfPages":[6],"citedExcerptSha256":sha256_text(excerpt)}
        check={"sourceIds":[sid,*month_ids],"expected":12,"actual":12}
        proof=quarter_scope(package,row,check,ev)
        self.assertEqual(set(proof),set(check["sourceIds"]))
        self.assertEqual(proof[sid]["completeOriginalScopeSha256"],sha256_text(excerpt))
        self.assertEqual(proof[sid]["periodRevenueTwdThousands"]["115\u5e741\u6708\u81f33\u6708"],12000)
        for mutation in ("omitted-month","extra-source","wrong-header","wrong-amount","wrong-raw","wrong-scope-hash","wrong-quarter","wrong-period","wrong-basis"):
            p,r,c,e=copy.deepcopy((package,row,check,ev))
            if mutation=="omitted-month":c["sourceIds"].pop()
            elif mutation=="extra-source":c["sourceIds"].append("other")
            elif mutation=="wrong-header":e[sid]["excerpt"]=excerpt.replace("115\u5e741","113\u5e741")
            elif mutation=="wrong-amount":e[sid]["excerpt"]=excerpt.replace("12,000","11,000")
            elif mutation=="wrong-raw":e[sid]["fileSha256"]="b"*64
            elif mutation=="wrong-scope-hash":e[sid]["citedExcerptSha256"]="b"*64
            elif mutation=="wrong-quarter":r["quarter"]=2
            elif mutation=="wrong-period":r["period"]="2026Q2"
            elif mutation=="wrong-basis":r["currency"]="USD"
            if mutation in ("wrong-header","wrong-amount"):e[sid]["citedExcerptSha256"]=sha256_text(e[sid]["excerpt"])
            with self.subTest(mutation=mutation),self.assertRaises(ValueError):quarter_scope(p,r,c,e)
