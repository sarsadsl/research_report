"""Official TWSE/TPEx closing price and P/E row verification for V1.1.
Trade date from actual exchange response; retrieval timestamp is not publication date.
No broker estimate, order placement, or new inference.
"""
import json,re
from pathlib import Path
from datetime import date,datetime
from decimal import Decimal
from .epc_review_plan import require,sha,canonical

API={
"https://openapi.twse.com.tw/v1/exchangeReport/STOCK_DAY_ALL":("Code","ClosingPrice","close"),
"https://openapi.twse.com.tw/v1/exchangeReport/BWIBBU_ALL":("Code","PEratio","pe"),
"https://www.tpex.org.tw/openapi/v1/tpex_mainboard_daily_close_quotes":("SecuritiesCompanyCode","Close","close"),
"https://www.tpex.org.tw/openapi/v1/tpex_mainboard_peratio_analysis":("SecuritiesCompanyCode","PriceEarningRatio","pe"),
}
def verify_market_rows(package,registry):
    require(package.get("schemaVersion")=="1.1.0","EPC_MARKET_SCHEMA_VERSION")
    sources={s["id"]:s for s in package["sources"]};rows=[];ticker=package["company"]["ticker"]
    for sid,s in sources.items():
        if s.get("url") not in API:continue
        key,field,kind=API[s["url"]];r=registry.get(sid)
        require(r and s.get("evidenceClass")=="official" and r["url"]==s["url"] and r["rawSha256"] in re.findall(r"(?<![a-f0-9])[a-f0-9]{64}(?![a-f0-9])",s.get("notes","")),"EPC_MARKET_SOURCE_BINDING")
        raw=Path(r["path"]).read_bytes();require(sha(raw)==r["rawSha256"],"EPC_MARKET_RAW_HASH")
        data=json.loads(raw);match=[x for x in data if str(x.get(key))==ticker];require(len(match)==1,"EPC_MARKET_ISSUER_ROW")
        row=match[0];d=str(row.get("Date"));require(bool(re.fullmatch(r"[0-9]{7}",d)),"EPC_MARKET_ROC_DATE");trade=date(int(d[:3])+1911,int(d[3:5]),int(d[5:7])).isoformat();require(s.get("coveredPeriods")==[trade] and trade<=package["asOfDate"] and s.get("publishedDate") is None,"EPC_MARKET_TRADE_DATE_OR_PUBLICATION")
        value=Decimal(str(row[field]).replace(",",""));require(value.is_finite() and value>0,"EPC_MARKET_NONNUMERIC")
        rows.append({"sourceId":sid,"rawSha256":r["rawSha256"],"tradeDate":trade,"metric":kind,"value":str(value),"row":row})
    close={r["sourceId"]:r for r in rows if r["metric"]=="close"}
    for snap in package.get("priceSnapshots",[]):
        linked=[close[sid] for sid in snap["sourceIds"] if sid in close];require(len(linked)==1 and snap["priceBasis"]=="official_close" and snap["currency"]=="TWD" and Decimal(str(snap["price"]))==Decimal(linked[0]["value"]) and snap["tradeDate"]==linked[0]["tradeDate"],"EPC_MARKET_PRICE_SNAPSHOT_MISMATCH")
        require(datetime.fromisoformat(snap["asOfTimestamp"].replace("Z","+00:00")).date()>=date.fromisoformat(snap["tradeDate"]),"EPC_MARKET_RETRIEVAL_DATE")
    result={"status":"OFFICIAL_ROWS_REPLAYED","rows":rows};result["rowProofHash"]=sha(canonical(result));return result


def verify_lk_issuer_monthly_2025(package,registry):
    from html.parser import HTMLParser
    class Table(HTMLParser):
        def __init__(self):super().__init__();self.rows=[];self.row=None;self.cell=None
        def handle_starttag(self,t,a):
            if t=="tr":self.row=[]
            elif t in ("th","td") and self.row is not None:self.cell=[]
        def handle_data(self,d):
            if self.cell is not None:self.cell.append(d)
        def handle_endtag(self,t):
            if t in ("th","td") and self.cell is not None:self.row.append(" ".join(self.cell).strip());self.cell=None
            elif t=="tr" and self.row is not None:self.rows.append(self.row);self.row=None
    sid="lk-6139-issuer-monthly-2025-reconciliation";s=next((x for x in package["sources"] if x["id"]==sid),None)
    require(package["company"]["slug"]=="lk-6139" and package["company"]["ticker"]=="6139" and s and s["evidenceClass"]=="official","EPC_LK_ISSUER_MONTHLY_SCOPE")
    r=registry.get(sid);url="https://www.lkeng.com.tw/tw/finance/month/2025%E5%B9%B4";require(r and s["url"]==r["url"]==url and r["rawSha256"]=="0a8e6ecf8000b72d42a8946f122774af70b595008972ce5b321ecbbc4b016fcc" and r["rawSha256"] in s.get("notes",""),"EPC_LK_ISSUER_MONTHLY_SOURCE_BINDING")
    raw=Path(r["path"]).read_bytes();require(sha(raw)==r["rawSha256"],"EPC_LK_ISSUER_MONTHLY_RAW_HASH")
    parser=Table();parser.feed(raw.decode("utf8"));require(any("合併營收" in cell for row in parser.rows for cell in row),"EPC_LK_ISSUER_MONTHLY_CONSOLIDATED_LABEL");rows=[]
    for month in range(1,13):
        matches=[x for x in parser.rows if len(x)==3 and x[0]==str(month)+"月"];require(len(matches)==1,"EPC_LK_ISSUER_MONTHLY_ROW")
        val=int(Decimal(matches[0][1].replace(",","")));m=next(x for x in package["monthlyRevenue"] if x["year"]==2025 and x["month"]==month);require(m["scale"]=="thousand" and m["currency"]=="TWD" and val==m["revenue"],"EPC_LK_ISSUER_MONTHLY_VALUE")
        rows.append({"period":f"2025-{month:02d}","revenueTwdThousand":val,"rawRow":matches[0]})
    return {"sourceId":sid,"rawSha256":r["rawSha256"],"rows":rows,"derivedQ4TwdThousand":sum(r["revenueTwdThousand"] for r in rows[-3:]),"derivedFYTwdThousand":sum(r["revenueTwdThousand"] for r in rows),"basis":"issuer reported monthly table; sums derived, no cause inferred"}

def verify_lk_board_revenue_2025(package,registry):
    from .epc_monthly_reference import BOARD,BOARD_URL,PINS
    from .evidence import extract_html_text
    require(package.get("schemaVersion")=="1.1.0" and package["company"]["slug"]=="lk-6139" and package["company"]["ticker"]=="6139","EPC_BOARD_SCOPE")
    matches=[s for s in package["sources"] if s["id"]==BOARD]
    require(len(matches)==1,"EPC_BOARD_SOURCE")
    s=matches[0];r=registry.get(BOARD)
    require(r and s["evidenceClass"]=="official" and s["url"]==r["url"]==BOARD_URL and r["rawSha256"]==PINS[BOARD][1] and r["rawSha256"] in s["notes"] and s["publishedDate"]=="2026-03-13" and s["coveredPeriods"]==["2025FY"] and s["publishedDate"]<=package["asOfDate"],"EPC_BOARD_IDENTITY")
    path=Path(r["path"]);require(sha(path.read_bytes())==r["rawSha256"],"EPC_BOARD_RAW_HASH")
    text=extract_html_text(path);require("事實發生日115/03/13" in text and "114/01/01~114/12/31" in text and "6139" in text,"EPC_BOARD_PERIOD")
    rows=[v for v in text.splitlines() if v.startswith("4.1月1日累計至本期止營業收入(仟元):")]
    require(len(rows)==1,"EPC_BOARD_ORIGINAL_ROW");value=int(rows[0].split(":")[-1].replace(",",""))
    annual=[a for a in package["actuals"] if a["period"]=="2025FY"]
    require(len(annual)==1 and annual[0]["currency"]=="TWD" and annual[0]["scale"]=="million" and annual[0]["evidenceClass"]=="official" and Decimal(str(annual[0]["revenue"]))*1000==value,"EPC_BOARD_ACTUAL_AMOUNT")
    return {"sourceId":BOARD,"rawSha256":r["rawSha256"],"publishedDate":"2026-03-13","period":"2025FY","valueTwdThousand":value,"rawRow":rows[0],"basis":"statutory financial report approved by Board; not monthly announcement revision"}
