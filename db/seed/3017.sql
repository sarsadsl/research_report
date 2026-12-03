PRAGMA foreign_keys = ON;

INSERT INTO research_companies
(id,ticker,market,name,slug,sector,industry,currency,description,status,created_at,updated_at)
VALUES
('avc-3017','3017','TW','奇鋐科技','avc-3017','電子工業','伺服器散熱與機構件','TWD','涵蓋散熱零件、機箱、伺服器系統相關組裝與轉軸。','active','2026-12-03','2026-12-03')
ON CONFLICT(id) DO UPDATE SET ticker=excluded.ticker,market=excluded.market,name=excluded.name,slug=excluded.slug,sector=excluded.sector,industry=excluded.industry,currency=excluded.currency,description=excluded.description,status=excluded.status,created_at=excluded.created_at,updated_at=excluded.updated_at;

INSERT INTO research_financial_actuals
(id,company_id,period,fiscal_year,quarter,revenue,gross_profit,gross_margin,operating_income,operating_margin,net_income,net_margin,eps,source_note,created_at)
VALUES
('avc-25q3','avc-3017','2025Q3',2025,3,38937,10172,26.12,8085,20.77,5339.3,13.71,13.67,'official; sources=avc-q3-ir,avc-filing-q3','2026-12-03'),
('avc-26q1','avc-3017','2026Q1',2026,1,49038,14597,29.77,12019,24.51,7915.619,16.14,20.17,'official; sources=avc-q2-ir,avc-filing-q1','2026-12-03'),
('avc-26q2','avc-3017','2026Q2',2026,2,49121,15999,32.57,13478,27.44,9567.347,19.48,24.37,'official; sources=avc-q2-ir,avc-filing-q2','2026-12-03'),
('avc-26q3','avc-3017','2026Q3',2026,3,59089,20010,33.86,16856,28.53,11563.76,19.57,29.32,'official; sources=avc-q3-ir,avc-filing-q3','2026-12-03'),
('avc-26ytd','avc-3017','2026年前三季累計',2026,NULL,157248,50606,32.18,42352,26.93,29046.726,18.47,73.86,'official; sources=avc-q3-ir,avc-filing-q3','2026-12-03')
ON CONFLICT(id) DO UPDATE SET company_id=excluded.company_id,period=excluded.period,fiscal_year=excluded.fiscal_year,quarter=excluded.quarter,revenue=excluded.revenue,gross_profit=excluded.gross_profit,gross_margin=excluded.gross_margin,operating_income=excluded.operating_income,operating_margin=excluded.operating_margin,net_income=excluded.net_income,net_margin=excluded.net_margin,eps=excluded.eps,source_note=excluded.source_note,created_at=excluded.created_at;

INSERT INTO research_monthly_revenue
(id,company_id,year,month,revenue,mom,yoy,created_at)
VALUES
('avc-2026m01','avc-3017',2026,1,17003.457,21.96,150.01,'2026-12-03'),
('avc-2026m02','avc-3017',2026,2,14017.32,-17.56,74.73,'2026-12-03'),
('avc-2026m03','avc-3017',2026,3,18017.169,28.53,111.72,'2026-12-03'),
('avc-2026m04','avc-3017',2026,4,15631.449,-13.24,71.62,'2026-12-03'),
('avc-2026m05','avc-3017',2026,5,15871.396,1.53,60.64,'2026-12-03'),
('avc-2026m06','avc-3017',2026,6,17618.119,11,66.11,'2026-12-03'),
('avc-2026m07','avc-3017',2026,7,18590.152,5.51,57.39,'2026-12-03'),
('avc-2026m08','avc-3017',2026,8,19481.068,4.79,54.34,'2026-12-03'),
('avc-2026m09','avc-3017',2026,9,21018.128,7.89,44.91,'2026-12-03'),
('avc-2026m10','avc-3017',2026,10,22102.758,5.16,34.35,'2026-12-03')
ON CONFLICT(id) DO UPDATE SET company_id=excluded.company_id,year=excluded.year,month=excluded.month,revenue=excluded.revenue,mom=excluded.mom,yoy=excluded.yoy,created_at=excluded.created_at;

INSERT INTO research_segments
(id,company_id,period,segment,revenue,share,is_estimate,created_at)
VALUES
('avc-mix-server','avc-3017','2026Q3','伺服器應用',38800,65,0,'2026-12-03'),
('avc-mix-other-tmg','avc-3017','2026Q3','TMG 其餘應用',11800,20,0,'2026-12-03'),
('avc-mix-sig','avc-3017','2026Q3','系統組裝（SIG）',4000,7,0,'2026-12-03'),
('avc-mix-fositek','avc-3017','2026Q3','轉軸（Fositek）',4500,8,0,'2026-12-03')
ON CONFLICT(id) DO UPDATE SET company_id=excluded.company_id,period=excluded.period,segment=excluded.segment,revenue=excluded.revenue,share=excluded.share,is_estimate=excluded.is_estimate,created_at=excluded.created_at;

INSERT INTO research_catalysts
(id,company_id,title,impact,status,notes,updated_at)
VALUES
('avc-cat-liquid','avc-3017','高功耗平台液冷放量','high','active','GPU 與客製 ASIC 專案節奏有別。冷板、歧管與機箱可提高單機供應價值；供應份額、驗證及量產時點仍須分開追蹤。','2026-12-03'),
('avc-cat-margin','avc-3017','產品價值量能否轉為獲利','high','active','新增品項、良率及自動化是毛利可能改善的三條路；若放量卻沒有轉成毛利，先查售價、產品組合與利用率。','2026-12-03')
ON CONFLICT(id) DO UPDATE SET company_id=excluded.company_id,title=excluded.title,impact=excluded.impact,status=excluded.status,notes=excluded.notes,updated_at=excluded.updated_at;

INSERT INTO research_risks
(id,company_id,title,impact,probability,status,notes,updated_at)
VALUES
('avc-risk-ramp','avc-3017','平台排程與驗證遞延','high','medium','watch','換代空窗及新平台驗證不確定；CDU 的系統認證與冷板、歧管等零件份額不是同一件事。','2026-12-03'),
('avc-risk-inv','avc-3017','備貨速度快於現金轉換','high','medium','watch','存貨與週轉天數同時上升；若下季出貨轉弱、應收拉長或自由現金流轉差，重新檢查備貨假設。','2026-12-03'),
('avc-risk-fx','avc-3017','匯率及擴產成本','high','medium','watch','外匯損益影響稅前數字；未確認稅後歸母及重複性前，不調整 EPS。新增產能還會增加折舊與爬坡成本。','2026-12-03')
ON CONFLICT(id) DO UPDATE SET company_id=excluded.company_id,title=excluded.title,impact=excluded.impact,probability=excluded.probability,status=excluded.status,notes=excluded.notes,updated_at=excluded.updated_at;

INSERT INTO research_signal_rules
(id,company_id,metric,green_condition,yellow_condition,red_condition,weight,notes)
VALUES
('avc-rule-1','avc-3017','月營收','實績趨勢改善且有官方資料佐證','指標轉弱或需下一期驗證','營運或現金轉換連續惡化',1,'research_inference; sources=avc-mops-2026-10'),
('avc-rule-2','avc-3017','毛利率','實績趨勢改善且有官方資料佐證','指標轉弱或需下一期驗證','營運或現金轉換連續惡化',1,'research_inference; sources=avc-q3-ir'),
('avc-rule-3','avc-3017','存貨週轉','實績趨勢改善且有官方資料佐證','指標轉弱或需下一期驗證','營運或現金轉換連續惡化',1,'research_inference; sources=avc-q3-ir')
ON CONFLICT(id) DO UPDATE SET company_id=excluded.company_id,metric=excluded.metric,green_condition=excluded.green_condition,yellow_condition=excluded.yellow_condition,red_condition=excluded.red_condition,weight=excluded.weight,notes=excluded.notes;

INSERT INTO research_signal_snapshots
(id,company_id,as_of_date,metric,status,value_text,source_type,notes)
VALUES
('avc-signal-1','avc-3017','2026-12-03','月營收','green','10 月 221.03 億元','official','月增 5.16%，年增 34.35%。'),
('avc-signal-2','avc-3017','2026-12-03','毛利率','green','Q3 33.86%','official','季增 1.29 個百分點；不等同液冷個別毛利率。'),
('avc-signal-3','avc-3017','2026-12-03','存貨週轉','yellow','Q3 160 天','official','較第二季增加 15 天，觀察次季出貨與營業現金流。')
ON CONFLICT(id) DO UPDATE SET company_id=excluded.company_id,as_of_date=excluded.as_of_date,metric=excluded.metric,status=excluded.status,value_text=excluded.value_text,source_type=excluded.source_type,notes=excluded.notes;

INSERT INTO research_sources
(id,company_id,source_type,source_group,source_title,published_date,url,file_name,notes,confidence)
VALUES
('avc-q3-ir','avc-3017','official','奇鋐科技','奇鋐 2026 年第三季法說簡報',NULL,'https://mopsov.twse.com.tw/server-java/FileDownLoad?fileName=301720261110M002.pdf&filePath=/home/html/nas/STR/&functionName=t100sb02_1&step=9',NULL,'p.3–4 損益（含兩年同期累計）、p.13 應用別、p.15–16 業外、p.17–19 資產及現金流。; accessed=2026-12-03; periods=2026Q3|2026YTDQ3|2025Q3|2025YTDQ3','high'),
('avc-q2-ir','avc-3017','official','奇鋐科技','奇鋐 2026 年第二季法說簡報',NULL,'https://mopsov.twse.com.tw/server-java/FileDownLoad?fileName=301720260812M001.pdf&filePath=/home/html/nas/STR/&functionName=t100sb02_1&step=9',NULL,'p.3–4 損益（含 2026H1／2025H1），p.13 應用別。; accessed=2026-12-03; periods=2026Q2|2026Q1|2025Q2|2026H1|2025H1','high'),
('avc-mops-2026-01','avc-3017','official','公開資訊觀測站','2026 年 1 月營業收入公告',NULL,'https://mopsov.twse.com.tw/nas/t21/sii/t21sc03_115_1_0.html',NULL,'公司代號 3017；原始金額為新台幣千元。; accessed=2026-12-03; periods=2026-01','high'),
('avc-mops-2026-02','avc-3017','official','公開資訊觀測站','2026 年 2 月營業收入公告',NULL,'https://mopsov.twse.com.tw/nas/t21/sii/t21sc03_115_2_0.html',NULL,'公司代號 3017；原始金額為新台幣千元。; accessed=2026-12-03; periods=2026-02','high'),
('avc-mops-2026-03','avc-3017','official','公開資訊觀測站','2026 年 3 月營業收入公告',NULL,'https://mopsov.twse.com.tw/nas/t21/sii/t21sc03_115_3_0.html',NULL,'公司代號 3017；原始金額為新台幣千元。; accessed=2026-12-03; periods=2026-03','high'),
('avc-mops-2026-04','avc-3017','official','公開資訊觀測站','2026 年 4 月營業收入公告',NULL,'https://mopsov.twse.com.tw/nas/t21/sii/t21sc03_115_4_0.html',NULL,'公司代號 3017；原始金額為新台幣千元。; accessed=2026-12-03; periods=2026-04','high'),
('avc-mops-2026-05','avc-3017','official','公開資訊觀測站','2026 年 5 月營業收入公告',NULL,'https://mopsov.twse.com.tw/nas/t21/sii/t21sc03_115_5_0.html',NULL,'公司代號 3017；原始金額為新台幣千元。; accessed=2026-12-03; periods=2026-05','high'),
('avc-mops-2026-06','avc-3017','official','公開資訊觀測站','2026 年 6 月營業收入公告',NULL,'https://mopsov.twse.com.tw/nas/t21/sii/t21sc03_115_6_0.html',NULL,'公司代號 3017；原始金額為新台幣千元。; accessed=2026-12-03; periods=2026-06','high'),
('avc-mops-2026-07','avc-3017','official','公開資訊觀測站','2026 年 7 月營業收入公告',NULL,'https://mopsov.twse.com.tw/nas/t21/sii/t21sc03_115_7_0.html',NULL,'公司代號 3017；原始金額為新台幣千元。; accessed=2026-12-03; periods=2026-07','high'),
('avc-mops-2026-08','avc-3017','official','公開資訊觀測站','2026 年 8 月營業收入公告',NULL,'https://mopsov.twse.com.tw/nas/t21/sii/t21sc03_115_8_0.html',NULL,'公司代號 3017；原始金額為新台幣千元。; accessed=2026-12-03; periods=2026-08','high'),
('avc-mops-2026-09','avc-3017','official','公開資訊觀測站','2026 年 9 月營業收入公告',NULL,'https://mopsov.twse.com.tw/nas/t21/sii/t21sc03_115_9_0.html',NULL,'公司代號 3017；原始金額為新台幣千元。; accessed=2026-12-03; periods=2026-09','high'),
('avc-mops-2026-10','avc-3017','official','公開資訊觀測站','2026 年 10 月營業收入公告',NULL,'https://mopsov.twse.com.tw/nas/t21/sii/t21sc03_115_10_0.html',NULL,'公司代號 3017；原始金額為新台幣千元。; accessed=2026-12-03; periods=2026-10','high'),
('avc-filing-q1','avc-3017','official','奇鋐科技／臺灣證券交易所','奇鋐 115 年第 1 季 IFRSs 合併財報',NULL,'https://doc.twse.com.tw/server-java/t57sb01?co_id=3017&colorchg=1&mtype=A&step=1&year=115',NULL,'證交所電子書清單選擇 202601_3017_AI1.pdf；合併損益表及每股盈餘附註。; accessed=2026-12-03; periods=2026Q1','high'),
('avc-filing-q2','avc-3017','official','奇鋐科技／臺灣證券交易所','奇鋐 115 年第 2 季 IFRSs 合併財報',NULL,'https://doc.twse.com.tw/server-java/t57sb01?co_id=3017&colorchg=1&mtype=A&step=1&year=115',NULL,'證交所電子書清單選擇 202602_3017_AI1.pdf；合併損益表及每股盈餘附註。; accessed=2026-12-03; periods=2026Q2','high'),
('avc-filing-q3','avc-3017','official','奇鋐科技／臺灣證券交易所','奇鋐 115 年第 3 季 IFRSs 合併財報',NULL,'https://doc.twse.com.tw/server-java/t57sb01?co_id=3017&colorchg=1&mtype=A&step=1&year=115',NULL,'證交所電子書清單選擇 202603_3017_AI1.pdf；合併損益表及每股盈餘附註。; accessed=2026-12-03; periods=2025Q3|2026Q3|2026YTDQ3','high')
ON CONFLICT(id) DO UPDATE SET company_id=excluded.company_id,source_type=excluded.source_type,source_group=excluded.source_group,source_title=excluded.source_title,published_date=excluded.published_date,url=excluded.url,file_name=excluded.file_name,notes=excluded.notes,confidence=excluded.confidence;

INSERT INTO research_reports
(id,company_id,title,slug,summary,thesis,status,version,html_path,pdf_path,created_at,updated_at,published_at)
VALUES
('avc-report-1','avc-3017','奇鋐 3017｜液冷放量之後，毛利能留多少？','avc-3017','液冷、客製 ASIC 與機櫃內零件增加供應機會，但良率、產品組合與備貨決定放量能否轉成現金。第三季伺服器應用營收約 388 億元，年比占比提高、季比小降；本季毛利率 33.86%。','把平台出貨、每機零件價值、量產良率與收現分開驗證。','published','1.1.0','/research/reports/avc-3017.html',NULL,'2026-12-03','2026-12-03','2026-12-03')
ON CONFLICT(id) DO UPDATE SET company_id=excluded.company_id,title=excluded.title,slug=excluded.slug,summary=excluded.summary,thesis=excluded.thesis,status=excluded.status,version=excluded.version,html_path=excluded.html_path,pdf_path=excluded.pdf_path,created_at=excluded.created_at,updated_at=excluded.updated_at,published_at=excluded.published_at;

INSERT INTO research_report_sections
(id,report_id,section_key,title,sort_order,content_json)
VALUES
('avc-section-1','avc-report-1','avc-section-1','研究摘要',1,'{"type":"summary","payloadRefs":["thesis"],"showSources":true}'),
('avc-section-2','avc-report-1','avc-section-2','官方財務實績',2,'{"type":"financial-table","payloadRefs":["actuals"],"showSources":true}'),
('avc-section-3','avc-report-1','avc-section-3','月營收',3,'{"type":"bar-chart","payloadRefs":["monthlyRevenue"],"showSources":true}'),
('avc-section-4','avc-report-1','avc-section-4','催化與風險',4,'{"type":"catalysts-risks","payloadRefs":["catalysts","risks"],"showSources":true}'),
('avc-section-5','avc-report-1','avc-section-5','資料邊界',5,'{"type":"sources","payloadRefs":["sources"],"showSources":true}'),
('avc-section-6','avc-report-1','avc-section-6','下一季查核',6,'{"type":"conclusion","payloadRefs":["thesis"],"showSources":true}'),
('avc-report-1-dashboard','avc-report-1','dashboard-config','Dashboard Config',0,'{"currentView":"偏多，仍需驗證。伺服器金額季增，不代表占比季增。第三季存貨週轉升至 160 天，下一季用毛利率、週轉與自由現金流檢查擴產是否真正兌現。","verificationChain":["官方實績與每股盈餘附註","內外資跨期假設、最新 EPS 分組","量產良率、存貨週轉與現金流"],"conclusion":"放量已反映在本業獲利。下一步看新增零件與專案能否彌補折舊、備貨與價格壓力，而不只看營收新高。","forecastScenario":"public-disclosures-only","headlineForecastYears":[],"focusMetric":{"field":"grossMargin","label":"毛利率"},"monthlyRevenue":{"focusYear":2026,"cumulativeThroughMonth":10,"unitDivisor":100,"unitLabel":"億"},"cagrCards":[],"estimateNote":"清點 138 筆 Drive 來源；112 筆去重後納入研究，另 26 筆重複。EPS 僅留第三季公布後且年度可辨識之最新版；內外資分組，不稱市場共識。原始券商檔僅供私人核對。 月營收入庫單位為百萬元（官方仟元先除以 1,000）；頁面再除以 100 顯示億元。","anonymousBrokerEps":{"asOf":"2026-11-24","rows":[{"fiscalYear":2026,"group":"domestic","sampleCount":2,"median":107.45},{"fiscalYear":2026,"group":"foreign","sampleCount":3,"median":107.89},{"fiscalYear":2027,"group":"domestic","sampleCount":2,"median":167.59},{"fiscalYear":2027,"group":"foreign","sampleCount":3,"median":160.22},{"fiscalYear":2028,"group":"domestic","sampleCount":1,"median":null},{"fiscalYear":2028,"group":"foreign","sampleCount":3,"median":214.06}]},"brokerReview":[{"period":"1–3 月｜平台與產品","reports":["內資從 GPU 換代追蹤冷板、歧管與快接頭；外資也把客製 ASIC 視為獨立需求，不只看單一 GPU 平台。","3 月部分外資加入手機均熱板假設；不是所有營收增量都屬於液冷。"],"assessment":"平台採用、供應份額與客戶量產時程是三件事，券商所估採用量不能當成已確認訂單。"},{"period":"4–6 月｜量與利分開","reports":["內資下修換代期間的短期拉貨，但部分上修良率與毛利假設；外資也辨識 GPU 轉換的出貨空窗。兩家可同口徑追蹤的外資，從 1–2 月至 5 月將 2027 EPS 上修約 26%–44%；這是樣本變動幅度，不是所有外資。"],"assessment":"Q2 營收約 491.21 億元、季增約 0.17%；毛利率卻從 Q1 的 29.77% 升至 32.57%。短期出貨不等於單位獲利。"},{"period":"7–9 月｜效率、擴產與同業","reports":["內資追蹤良率、自動化及雙面冷板；外資關注客製 ASIC 量產。比較奇鋐與雙鴻時先看同層的冷板、歧管與機櫃內零件。","CDU 屬系統層；有無認證不能直接代替零件供應份額。缺同口徑資料，不排名市占與毛利。"],"assessment":"9 月底存貨 752.65 億元、週轉 160 天。擴產計畫尚非量產，放量檢查應加入存貨與現金。"},{"period":"11 月｜研判與官方對照","reports":["同一家券商跨期比較顯示，年初到下半年多次修正液冷與 ASIC 假設；第三季後，外資 2027 EPS 有上修也有小幅下修。","歷史與調整後口徑只供比較；當期矩陣只採較新、年度可辨識且分組口徑清楚的估計。"],"assessment":"伺服器應用占比：Q2 法說第 13 頁為 66%，Q3 為 65%、上年 Q3 為 54%；Q3 EPS 採財報附註基本 EPS 29.32 元。"}]}')
ON CONFLICT(id) DO UPDATE SET report_id=excluded.report_id,section_key=excluded.section_key,title=excluded.title,sort_order=excluded.sort_order,content_json=excluded.content_json;

INSERT INTO research_earnings_quality
(id,report_id,company_id,as_of_date,review_status,l2_status,payload_json,payload_hash,updated_at)
VALUES
('avc-report-1-eq01','avc-report-1','avc-3017','2026-12-03','WARN','PASS','{"standard":"EQ-01-v1","reviewStatus":"WARN","reviewedAt":"2026-12-03","reviewer":"依公開法說數字核對","notes":"115 年第三季為保留核閱結論；基本 EPS 已重算。公司未逐項揭露業外的稅後歸母效果，本報告不自行調整 EPS。","coverageNote":"涵蓋 2026Q3 單季及前三季；業外橋接採法說百萬元整數，EPS 分子與分母採財報精確口徑。 權益欄為合併權益合計 752.88 億元，包含非控制權益；歸屬母公司權益 672.69 億元不是同一口徑。","periods":[{"id":"avc-eq-2026Q3","period":"2026Q3","periodType":"quarter","currency":"TWD","scale":"million","revenue":59089,"operatingIncome":16856,"pretaxIncome":16752,"incomeTax":4165.969,"nonOperatingNet":-104,"netIncomeAttributable":11563.76,"reportedEps":29.32,"weightedAverageShares":394.43,"shareholdersEquity":75288,"normalizedEps":null,"adjustments":[],"sourceIds":["avc-q3-ir","avc-filing-q3"],"claimIds":["avc-profit","avc-fx"],"normalizationNote":"以已核閱的歸母淨利與加權平均股數重算基本 EPS；不將業外稅前數額直接加回。"},{"id":"avc-eq-2026YTDQ3","period":"2026YTDQ3","periodType":"ytd","currency":"TWD","scale":"million","revenue":157248,"operatingIncome":42352,"pretaxIncome":42666,"incomeTax":11127.165,"nonOperatingNet":314,"netIncomeAttributable":29046.726,"reportedEps":73.86,"weightedAverageShares":393.291,"shareholdersEquity":75288,"normalizedEps":null,"adjustments":[],"sourceIds":["avc-q3-ir","avc-filing-q3"],"claimIds":["avc-profit","avc-fx"],"normalizationNote":"以已核閱的歸母淨利與加權平均股數重算基本 EPS；不將業外稅前數額直接加回。"}],"qualitativeFlags":[],"l2":{"status":"PASS","summary":"第三季營業利益 168.56 億元減業外淨損 1.04 億元，等於稅前淨利 167.52 億元。前三季營業利益 423.52 億元加業外 3.14 億元，等於稅前淨利 426.66 億元。","sourceIds":["avc-q3-ir","avc-filing-q3"],"claimIds":["avc-fx","avc-profit"]},"valuation":{"epsBasis":"not_applicable","doubleCountChecked":true,"notes":"正式版只呈現官方實績及匿名 EPS 樣本，不給目標價。情境方向：認證遞延、良率或收現不及預期時，應同步下修獲利與本益比假設；未用歷史 EPS 正常化。"}}','d8a8a31fd79ea490f2d3a1f2f66a8b174ae1b5511e901d59bed00f78dab4c285','2026-12-03')
ON CONFLICT(id) DO UPDATE SET report_id=excluded.report_id,company_id=excluded.company_id,as_of_date=excluded.as_of_date,review_status=excluded.review_status,l2_status=excluded.l2_status,payload_json=excluded.payload_json,payload_hash=excluded.payload_hash,updated_at=excluded.updated_at;


-- Remove stale rows only after all canonical rows have been upserted.

DELETE FROM research_financial_actuals WHERE company_id='avc-3017' AND id NOT IN ('avc-25q3','avc-26q1','avc-26q2','avc-26q3','avc-26ytd');

DELETE FROM research_monthly_revenue WHERE company_id='avc-3017' AND id NOT IN ('avc-2026m01','avc-2026m02','avc-2026m03','avc-2026m04','avc-2026m05','avc-2026m06','avc-2026m07','avc-2026m08','avc-2026m09','avc-2026m10');

DELETE FROM research_segments WHERE company_id='avc-3017' AND id NOT IN ('avc-mix-server','avc-mix-other-tmg','avc-mix-sig','avc-mix-fositek');

DELETE FROM research_forecasts WHERE company_id='avc-3017';

DELETE FROM research_capacity_events WHERE company_id='avc-3017';

DELETE FROM research_catalysts WHERE company_id='avc-3017' AND id NOT IN ('avc-cat-liquid','avc-cat-margin');

DELETE FROM research_risks WHERE company_id='avc-3017' AND id NOT IN ('avc-risk-ramp','avc-risk-inv','avc-risk-fx');

DELETE FROM research_signal_rules WHERE company_id='avc-3017' AND id NOT IN ('avc-rule-1','avc-rule-2','avc-rule-3');

DELETE FROM research_signal_snapshots WHERE company_id='avc-3017' AND id NOT IN ('avc-signal-1','avc-signal-2','avc-signal-3');

DELETE FROM research_sources WHERE company_id='avc-3017' AND id NOT IN ('avc-q3-ir','avc-q2-ir','avc-mops-2026-01','avc-mops-2026-02','avc-mops-2026-03','avc-mops-2026-04','avc-mops-2026-05','avc-mops-2026-06','avc-mops-2026-07','avc-mops-2026-08','avc-mops-2026-09','avc-mops-2026-10','avc-filing-q1','avc-filing-q2','avc-filing-q3');

DELETE FROM research_reports WHERE company_id='avc-3017' AND id NOT IN ('avc-report-1');

DELETE FROM research_report_sections WHERE report_id='avc-report-1' AND id NOT IN ('avc-section-1','avc-section-2','avc-section-3','avc-section-4','avc-section-5','avc-section-6','avc-report-1-dashboard');
