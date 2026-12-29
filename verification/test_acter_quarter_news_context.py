import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from .generic_review_context import _acter_quarter_news_excerpt, _ACTER_QUARTER_NEWS


class ActerQuarterNewsTest(unittest.TestCase):
    def test_exact_source_and_claim(self):
        for sid,(period,url,pinned,eps) in _ACTER_QUARTER_NEWS.items():
            with self.subTest(period=period), tempfile.TemporaryDirectory() as tmp:
                path=Path(tmp)/'issuer.html'
                raw=f'股票代碼：5536 {period[:4]}年第四季合併營收；每股稅後盈餘(EPS)達{eps:g}元。'
                path.write_text(raw,encoding='utf-8')
                digest=hashlib.sha256(path.read_bytes()).hexdigest()
                pkg={'company':{'slug':'acter-5536','ticker':'5536'},'actuals':[{'period':period,'eps':eps,'sourceIds':[sid]}]}
                source={'url':url,'coveredPeriods':[period]}
                # Synthetic raw file is scoped to this test; production pins never changed.
                with patch.dict(_ACTER_QUARTER_NEWS,{sid:(period,url,digest,eps)}):
                    self.assertIn(raw,_acter_quarter_news_excerpt(pkg,sid,source,raw,digest,path))
                    for pp,ss,tt,dd in [
                        ({**pkg,'company':{'slug':'other','ticker':'5536'}},source,raw,digest),
                        ({**pkg,'company':{'slug':'acter-5536','ticker':'5537'}},source,raw,digest),
                        (pkg,{**source,'url':url+'?different'},raw,digest),
                        (pkg,{**source,'coveredPeriods':['2024FY']},raw,digest),
                        (pkg,source,raw,'0'*64),
                        (pkg,source,'other period',digest),
                        ({**pkg,'actuals':[{'period':period,'eps':eps+1,'sourceIds':[sid]}]},source,raw,digest),
                        ({**pkg,'actuals':[{'period':period,'eps':eps,'sourceIds':[]}]},source,raw,digest),
                    ]:
                        with self.assertRaises(ValueError):_acter_quarter_news_excerpt(pp,sid,ss,tt,dd,path)
                    path.write_text('tampered',encoding='utf-8')
                    with self.assertRaises(ValueError):_acter_quarter_news_excerpt(pkg,sid,source,raw,digest,path)
