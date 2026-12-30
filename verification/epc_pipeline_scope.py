"""Exact LK official issuer order charts; original period/rightmost bar bounds.
No aggregate recognition/collection inference. The order and backlog measures are distinct.
"""
from pathlib import Path
from decimal import Decimal
import re,unicodedata,pymupdf
from .epc_review_plan import require,sha,canonical

TITLE={"new_orders":"新簽約合約金額及分佈","backlog":"尚未施工工程合約金額及分佈"}
# Only these issuer-disclosed dated chart layouts, not arbitrary same-domain PDFs.
PLANS={"lk-investor-20260723":("2026-06-30","2026-07-23","https://cdn.financialreports.eu/financialreports/media/filings/52509/2026/RNS/52509_rns_2026-07-23_b5eed271-95f7-4165-bbb8-fbbf2c95ad9d.pdf"),"lk-investor-20261224":("2026-11-30","2026-12-24","https://www.lkeng.com.tw/uploads/images/InvestorRelations/InvestorConference/IC_20261224.pdf")}

def verify_lk_pipeline_metrics(package,registry):
    require(package.get("schemaVersion")=="1.1.0" and package["company"]["slug"]=="lk-6139" and package["company"]["ticker"]=="6139","EPC_PIPELINE_IDENTITY")
    sources={s["id"]:s for s in package["sources"]};result=[]
    for metric in package["industryMetrics"]:
        kind=metric["metricId"]
        if kind not in TITLE:continue
        require(metric["profileId"]=="cleanroom_epc" and metric["evidenceStatus"]=="official_actual" and metric["currency"]=="TWD" and metric["scale"]=="million" and metric["unit"]=="money" and len(metric["sourceIds"])==1,"EPC_PIPELINE_METRIC_SCOPE")
        sid=metric["sourceIds"][0];plan=PLANS.get(sid);source=sources.get(sid);reg=registry.get(sid);require(plan and source and reg,"EPC_PIPELINE_SOURCE_PLAN")
        end,publication,url=plan;require(source.get("url")==reg.get("url")==url and source.get("publishedDate")==publication and source["evidenceClass"]=="official" and reg["rawSha256"] in re.findall(r"(?<![a-f0-9])[a-f0-9]{64}(?![a-f0-9])",source.get("notes","")),"EPC_PIPELINE_SOURCE_BINDING")
        expected_start="2026-01-01" if kind=="new_orders" else end;period=metric["period"];require(period=={"kind":"ytd" if kind=="new_orders" else "point_in_time","fiscalYear":2026,"fiscalQuarter":None,"startDate":expected_start,"endDate":end} and metric["basis"]==("flow_orders" if kind=="new_orders" else "stock_backlog"),"EPC_PIPELINE_DATE_BASIS")
        raw=Path(reg["path"]).read_bytes();require(sha(raw)==reg["rawSha256"],"EPC_PIPELINE_RAW_HASH")
        page_num=13 if kind=="new_orders" else 14;month=int(end[5:7]);day=int(end[8:10]);period_label=f"115年1-{month}月" if kind=="new_orders" else f"115年{month}月{day}日"
        with pymupdf.open(stream=raw,filetype="pdf") as pdf:
            page=pdf[page_num-1];text=page.get_text(sort=True);compact=re.sub(r"\s+","",unicodedata.normalize("NFKC",text));require(all(x in compact for x in (TITLE[kind],period_label,"單位:新台幣億元","亞翔工程股份有限公司")),"EPC_PIPELINE_PAGE_LABELS")
            if not (sid=="lk-investor-20260723" and kind=="new_orders"):require("資料來源:公司自結數" in compact,"EPC_PIPELINE_SELF_COMPILED_MARKER")
            # Original five chart-bar decimal labels, excluding left Y-axis and right pies.
            w=page.rect.width;labels=sorted([(x[0]+x[2])/2,x[4],list(x[:4])] for x in page.get_text("words") if re.fullmatch(r"[\d,]+\.\d{2}",x[4]) and .08*w<(x[0]+x[2])/2<.57*w);require(len(labels)==5 and all(.05*w<b[0]-a[0]<.12*w for a,b in zip(labels,labels[1:])),"EPC_PIPELINE_LAYOUT_AMBIGUOUS")
            x,label,bbox=labels[-1];require(.44*w<x<.53*w,"EPC_PIPELINE_RIGHTMOST_BAR_POSITION")
            actual=Decimal(label.replace(",",""))*100;require(actual==Decimal(str(metric["value"])),"EPC_PIPELINE_VALUE_MISMATCH")
            result.append({"metricId":metric["id"],"sourceId":sid,"rawSha256":reg["rawSha256"],"pdfPage":page_num,"rawPageTextHash":sha(text.encode("utf8")),"periodLabel":period_label,"rightmostLabel":label,"labelBbox":bbox,"fiveBarLabels":labels,"valueTwdMillion":int(actual)})
    out={"status":"OFFICIAL_ISSUER_CHART_SCOPE_REPLAYED","rows":result};out["proofHash"]=sha(canonical(out));return out
