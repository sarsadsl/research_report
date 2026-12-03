PRAGMA foreign_keys = ON;

INSERT INTO research_companies
(id,ticker,market,name,slug,sector,industry,currency,description,status,created_at,updated_at)
VALUES
('saa-6438','6438','TW','迅得機械','saa-6438','上市公司','自動化設備','TWD','本報告整理公開營收、財務實績及基本每股盈餘。','active','2026-12-02','2026-12-02')
ON CONFLICT(id) DO UPDATE SET ticker=excluded.ticker,market=excluded.market,name=excluded.name,slug=excluded.slug,sector=excluded.sector,industry=excluded.industry,currency=excluded.currency,description=excluded.description,status=excluded.status,created_at=excluded.created_at,updated_at=excluded.updated_at;

INSERT INTO research_financial_actuals
(id,company_id,period,fiscal_year,quarter,revenue,gross_profit,gross_margin,operating_income,operating_margin,net_income,net_margin,eps,source_note,created_at)
VALUES
('saa-2026q3','saa-6438','2026Q3',2026,3,1944.767,564.34,29.0184,261.136,13.4276,201.376,10.3548,2.33,'official; sources=saa-q3','2026-12-02'),
('saa-2026ytdq3','saa-6438','2026年前三季累計',2026,NULL,5513.22,1496.886,27.1508,662.154,12.0103,505.296,9.1652,6.12,'official; sources=saa-q3','2026-12-02')
ON CONFLICT(id) DO UPDATE SET company_id=excluded.company_id,period=excluded.period,fiscal_year=excluded.fiscal_year,quarter=excluded.quarter,revenue=excluded.revenue,gross_profit=excluded.gross_profit,gross_margin=excluded.gross_margin,operating_income=excluded.operating_income,operating_margin=excluded.operating_margin,net_income=excluded.net_income,net_margin=excluded.net_margin,eps=excluded.eps,source_note=excluded.source_note,created_at=excluded.created_at;

INSERT INTO research_monthly_revenue
(id,company_id,year,month,revenue,mom,yoy,created_at)
VALUES
('saa-2025m1','saa-6438',2025,1,508.82,19.29,19.18,'2026-12-02'),
('saa-2025m2','saa-6438',2025,2,469.109,-7.8,26.15,'2026-12-02'),
('saa-2025m3','saa-6438',2025,3,577.083,23.01,21.6,'2026-12-02'),
('saa-2025m4','saa-6438',2025,4,481.472,-16.56,11.22,'2026-12-02'),
('saa-2025m5','saa-6438',2025,5,537.887,11.71,34.4,'2026-12-02'),
('saa-2025m6','saa-6438',2025,6,612.058,13.78,46.94,'2026-12-02'),
('saa-2025m7','saa-6438',2025,7,605.495,-1.07,41.73,'2026-12-02'),
('saa-2025m8','saa-6438',2025,8,529.101,-12.61,28.1,'2026-12-02'),
('saa-2025m9','saa-6438',2025,9,531.46,0.44,12.13,'2026-12-02'),
('saa-2025m10','saa-6438',2025,10,525.839,-1.05,26.39,'2026-12-02'),
('saa-2025m11','saa-6438',2025,11,570.456,8.48,29.22,'2026-12-02'),
('saa-2025m12','saa-6438',2025,12,518.657,-9.08,21.6,'2026-12-02'),
('saa-2026m01','saa-6438',2026,1,565.533,9.03,11.14,'2026-12-02'),
('saa-2026m02','saa-6438',2026,2,511.781,-9.5,9.09,'2026-12-02'),
('saa-2026m03','saa-6438',2026,3,667.469,30.42,15.66,'2026-12-02'),
('saa-2026m04','saa-6438',2026,4,638.366,-4.36,32.58,'2026-12-02'),
('saa-2026m05','saa-6438',2026,5,592.379,-7.2,10.13,'2026-12-02'),
('saa-2026m06','saa-6438',2026,6,592.925,0.09,-3.12,'2026-12-02'),
('saa-2026m07','saa-6438',2026,7,638.075,7.61,5.38,'2026-12-02'),
('saa-2026m08','saa-6438',2026,8,611.32,-4.19,15.53,'2026-12-02'),
('saa-2026m09','saa-6438',2026,9,695.372,13.74,30.84,'2026-12-02'),
('saa-2026m10','saa-6438',2026,10,673.472,-3.14,28.07,'2026-12-02')
ON CONFLICT(id) DO UPDATE SET company_id=excluded.company_id,year=excluded.year,month=excluded.month,revenue=excluded.revenue,mom=excluded.mom,yoy=excluded.yoy,created_at=excluded.created_at;

INSERT INTO research_sources
(id,company_id,source_type,source_group,source_title,published_date,url,file_name,notes,confidence)
VALUES
('saa-q3','saa-6438','official','迅得機械','115年第三季合併財報',NULL,'https://www.saa-symtek.com/zh_tw/INVESTOR/download/SAA%EF%BC%8D115Q3%E5%90%88%E4%BD%B5%E8%B2%A1%E5%A0%B1(final).pdf',NULL,'PDF第6頁損益表、第42至43頁附註29；EPS採基本口徑。; accessed=2026-12-02; periods=2026Q3|2026YTD','high'),
('saa-2025-audit','saa-6438','official','迅得機械','114年度查核合併財報',NULL,'https://www.saa-symtek.com/zh_tw/INVESTOR/download/SAA%EF%BC%8D114Q4%E5%90%88%E4%BD%B5%E8%B2%A1%E5%A0%B1.pdf',NULL,'合併綜合損益表銷貨收入6,467,437仟元，與12月更正後全年同額。; accessed=2026-12-03; periods=2025','high'),
('saa-dec-correction','saa-6438','official','迅得機械／公開資訊觀測站','114年12月更正後營收申報（公開資訊觀測站彙總）',NULL,'https://mopsov.twse.com.tw/nas/t21/sii/t21sc03_114_12_0.html',NULL,'公開資訊觀測站114年12月歷史表，迅得6438：月營收518,657千元，累計6,467,437千元。; accessed=2026-12-03; periods=2025-12','high'),
('saa-2026-rev-twse','saa-6438','official','臺灣證券交易所','上市公司每月營業收入彙總表：6438／資料年月11510',NULL,'https://openapi.twse.com.tw/v1/opendata/t187ap05_L',NULL,'出表1151117；本月673,472仟元、上月695,372仟元、累計6,186,692仟元。資料是按最新快照變動。; accessed=2026-12-03; periods=2026-09|2026-10','high'),
('saa-mops-2026-01','saa-6438','official','公開資訊觀測站','迅得 2026-01 月營收（千元）',NULL,'https://mopsov.twse.com.tw/nas/t21/sii/t21sc03_115_1_0.html',NULL,'6438刊載當月金額及年增率；仟元。; accessed=2026-12-03; periods=2026-01','high'),
('saa-mops-2026-02','saa-6438','official','公開資訊觀測站','迅得 2026-02 月營收（千元）',NULL,'https://mopsov.twse.com.tw/nas/t21/sii/t21sc03_115_2_0.html',NULL,'6438刊載當月金額及年增率；仟元。二月公告累計略高於兩月個別公告合計1仟元，按各月公告金額保留。; accessed=2026-12-03; periods=2026-02','high'),
('saa-mops-2026-03','saa-6438','official','公開資訊觀測站','迅得 2026-03 月營收（千元）',NULL,'https://mopsov.twse.com.tw/nas/t21/sii/t21sc03_115_3_0.html',NULL,'6438刊載當月金額及年增率；仟元。; accessed=2026-12-03; periods=2026-03','high'),
('saa-mops-2026-04','saa-6438','official','公開資訊觀測站','迅得 2026-04 月營收（千元）',NULL,'https://mopsov.twse.com.tw/nas/t21/sii/t21sc03_115_4_0.html',NULL,'6438刊載當月金額及年增率；仟元。; accessed=2026-12-03; periods=2026-04','high'),
('saa-mops-2026-05','saa-6438','official','公開資訊觀測站','迅得 2026-05 月營收（千元）',NULL,'https://mopsov.twse.com.tw/nas/t21/sii/t21sc03_115_5_0.html',NULL,'6438刊載當月金額及年增率；仟元。; accessed=2026-12-03; periods=2026-05','high'),
('saa-mops-2026-06','saa-6438','official','公開資訊觀測站','迅得 2026-06 月營收（千元）',NULL,'https://mopsov.twse.com.tw/nas/t21/sii/t21sc03_115_6_0.html',NULL,'6438刊載當月金額及年增率；仟元。; accessed=2026-12-03; periods=2026-06','high'),
('saa-mops-2026-07','saa-6438','official','公開資訊觀測站','迅得 2026-07 月營收（千元）',NULL,'https://mopsov.twse.com.tw/nas/t21/sii/t21sc03_115_7_0.html',NULL,'6438刊載當月金額及年增率；仟元。; accessed=2026-12-03; periods=2026-07','high'),
('saa-mops-2026-08','saa-6438','official','公開資訊觀測站','迅得 2026-08 月營收（千元）',NULL,'https://mopsov.twse.com.tw/nas/t21/sii/t21sc03_115_8_0.html',NULL,'6438刊載當月金額及年增率；仟元。; accessed=2026-12-03; periods=2026-08','high'),
('saa-mops-2026-09','saa-6438','official','公開資訊觀測站','迅得 2026-09 月營收（千元）',NULL,'https://mopsov.twse.com.tw/nas/t21/sii/t21sc03_115_9_0.html',NULL,'6438刊載當月金額及年增率；仟元。; accessed=2026-12-03; periods=2026-09','high'),
('saa-mops-2026-10','saa-6438','official','公開資訊觀測站','迅得 2026-10 月營收（千元）',NULL,'https://mopsov.twse.com.tw/nas/t21/sii/t21sc03_115_10_0.html',NULL,'6438刊載當月金額及年增率；仟元。; accessed=2026-12-03; periods=2026-10','high'),
('saa-mops-2025-01','saa-6438','official','公開資訊觀測站','迅得 2025-01 月營收（千元）',NULL,'https://mopsov.twse.com.tw/nas/t21/sii/t21sc03_114_1_0.html',NULL,'上市公司累計與當月營收。; accessed=2026-12-03; periods=2025-01','high'),
('saa-mops-2025-02','saa-6438','official','公開資訊觀測站','迅得 2025-02 月營收（千元）',NULL,'https://mopsov.twse.com.tw/nas/t21/sii/t21sc03_114_2_0.html',NULL,'上市公司累計與當月營收。; accessed=2026-12-03; periods=2025-02','high'),
('saa-mops-2025-03','saa-6438','official','公開資訊觀測站','迅得 2025-03 月營收（千元）',NULL,'https://mopsov.twse.com.tw/nas/t21/sii/t21sc03_114_3_0.html',NULL,'上市公司累計與當月營收。; accessed=2026-12-03; periods=2025-03','high'),
('saa-mops-2025-04','saa-6438','official','公開資訊觀測站','迅得 2025-04 月營收（千元）',NULL,'https://mopsov.twse.com.tw/nas/t21/sii/t21sc03_114_4_0.html',NULL,'上市公司累計與當月營收。; accessed=2026-12-03; periods=2025-04','high'),
('saa-mops-2025-05','saa-6438','official','公開資訊觀測站','迅得 2025-05 月營收（千元）',NULL,'https://mopsov.twse.com.tw/nas/t21/sii/t21sc03_114_5_0.html',NULL,'上市公司累計與當月營收。; accessed=2026-12-03; periods=2025-05','high'),
('saa-mops-2025-06','saa-6438','official','公開資訊觀測站','迅得 2025-06 月營收（千元）',NULL,'https://mopsov.twse.com.tw/nas/t21/sii/t21sc03_114_6_0.html',NULL,'上市公司累計與當月營收。; accessed=2026-12-03; periods=2025-06','high'),
('saa-mops-2025-07','saa-6438','official','公開資訊觀測站','迅得 2025-07 月營收（千元）',NULL,'https://mopsov.twse.com.tw/nas/t21/sii/t21sc03_114_7_0.html',NULL,'上市公司累計與當月營收。; accessed=2026-12-03; periods=2025-07','high'),
('saa-mops-2025-08','saa-6438','official','公開資訊觀測站','迅得 2025-08 月營收（千元）',NULL,'https://mopsov.twse.com.tw/nas/t21/sii/t21sc03_114_8_0.html',NULL,'上市公司累計與當月營收。; accessed=2026-12-03; periods=2025-08','high'),
('saa-mops-2025-09','saa-6438','official','公開資訊觀測站','迅得 2025-09 月營收（千元）',NULL,'https://mopsov.twse.com.tw/nas/t21/sii/t21sc03_114_9_0.html',NULL,'上市公司累計與當月營收。; accessed=2026-12-03; periods=2025-09','high'),
('saa-mops-2025-10','saa-6438','official','公開資訊觀測站','迅得 2025-10 月營收（千元）',NULL,'https://mopsov.twse.com.tw/nas/t21/sii/t21sc03_114_10_0.html',NULL,'上市公司累計與當月營收。; accessed=2026-12-03; periods=2025-10','high'),
('saa-mops-2025-11','saa-6438','official','公開資訊觀測站','迅得 2025-11 月營收（千元）',NULL,'https://mopsov.twse.com.tw/nas/t21/sii/t21sc03_114_11_0.html',NULL,'上市公司累計與當月營收。; accessed=2026-12-03; periods=2025-11','high')
ON CONFLICT(id) DO UPDATE SET company_id=excluded.company_id,source_type=excluded.source_type,source_group=excluded.source_group,source_title=excluded.source_title,published_date=excluded.published_date,url=excluded.url,file_name=excluded.file_name,notes=excluded.notes,confidence=excluded.confidence;

INSERT INTO research_reports
(id,company_id,title,slug,summary,thesis,status,version,html_path,pdf_path,created_at,updated_at,published_at)
VALUES
('saa-report-1','saa-6438','迅得 6438｜官方財務與營收追蹤','saa-6438','本報告僅使用公開財報及營收揭露。2026年第三季合併財報為保留核閱結論：部分被投資公司財報未經核閱，如經核閱，合併財報可能調整。 另列匿名券商 EPS 統計，與官方實績分開。','分列合併本期淨利、歸屬母公司淨利與基本EPS，並以官方揭露追蹤月營收。','published','1.0.9','/research/reports/saa-6438.html',NULL,'2026-12-02','2026-12-02','2026-12-03')
ON CONFLICT(id) DO UPDATE SET company_id=excluded.company_id,title=excluded.title,slug=excluded.slug,summary=excluded.summary,thesis=excluded.thesis,status=excluded.status,version=excluded.version,html_path=excluded.html_path,pdf_path=excluded.pdf_path,created_at=excluded.created_at,updated_at=excluded.updated_at,published_at=excluded.published_at;

INSERT INTO research_report_sections
(id,report_id,section_key,title,sort_order,content_json)
VALUES
('saa-section-1','saa-report-1','saa-section-1','投資摘要',1,'{"type":"summary","payloadRefs":["thesis"],"showSources":true}'),
('saa-section-2','saa-report-1','saa-section-2','官方財務實績',2,'{"type":"financial-table","payloadRefs":["actuals"],"showSources":true}'),
('saa-section-3','saa-report-1','saa-section-3','官方月營收：2025更正後及2026年1–10月',3,'{"type":"bar-chart","payloadRefs":["monthlyRevenue"],"showSources":true}'),
('saa-section-5','saa-report-1','saa-section-5','來源與資料界線',4,'{"type":"sources","payloadRefs":["sources"],"showSources":true}'),
('saa-section-6','saa-report-1','saa-section-6','後續驗證',5,'{"type":"conclusion","payloadRefs":["thesis"],"showSources":true}'),
('saa-report-1-dashboard','saa-report-1','dashboard-config','Dashboard Config',0,'{"currentView":"公開資訊觀測站2026年1–10月逐月資料已齊，逐月合計與10月公告累計61.86692億元相符；2月當期公告累計有1仟元時點差，未回填推論。","verificationChain":["官方實績與EPS口徑","官方月營收覆蓋期間","下一期官方財報及營收公告"],"conclusion":"基本EPS以歸屬母公司淨利計算，並非以合併本期淨利計算。2026年前三季基本EPS 6.12元，去年同期4.17元。","forecastScenario":"public-disclosures-only","headlineForecastYears":[],"focusMetric":{"field":"grossMargin","label":"毛利率"},"monthlyRevenue":{"focusYear":2026,"cumulativeThroughMonth":10,"unitDivisor":100,"unitLabel":"億"},"cagrCards":[],"estimateNote":"實績採官方揭露。EPS 預估只刊載匿名彙整；小樣本不代表市場共識或公司指引。","anonymousBrokerEps":{"asOf":"2026-11-24","rows":[{"fiscalYear":2026,"group":"domestic","sampleCount":1,"median":null},{"fiscalYear":2027,"group":"domestic","sampleCount":2,"median":11.93}]}}')
ON CONFLICT(id) DO UPDATE SET report_id=excluded.report_id,section_key=excluded.section_key,title=excluded.title,sort_order=excluded.sort_order,content_json=excluded.content_json;

INSERT INTO research_earnings_quality
(id,report_id,company_id,as_of_date,review_status,l2_status,payload_json,payload_hash,updated_at)
VALUES
('saa-report-1-eq01','saa-report-1','saa-6438','2026-12-02','WARN','PASS','{"standard":"EQ-01-v1","reviewStatus":"WARN","reviewedAt":"2026-12-03","reviewer":"本機按官方財報初核","notes":"資料有保留核閱結論，且未逐項估算業外稅後歸母影響。","coverageNote":"限 2026 年第三季及前三季累計，並非完整三年及四季追蹤；據公告合併財報第 5–6 頁及每股盈餘附註。","periods":[{"id":"saa-eq-2026q3","period":"2026Q3","periodType":"quarter","currency":"TWD","scale":"million","revenue":1944.767,"operatingIncome":261.136,"pretaxIncome":264.896,"incomeTax":63.52,"nonOperatingNet":3.76,"netIncomeAttributable":191.584,"reportedEps":2.33,"weightedAverageShares":82.206,"shareholdersEquity":6134.774,"normalizedEps":null,"adjustments":[],"sourceIds":["saa-q3"],"claimIds":["saa-actual"],"normalizationNote":"只列財報基本EPS，未推算各項業外損益的稅後歸母影響，故不填正常化EPS。"},{"id":"saa-eq-2026ytdq3","period":"2026YTDQ3","periodType":"ytd","currency":"TWD","scale":"million","revenue":5513.22,"operatingIncome":662.154,"pretaxIncome":659.599,"incomeTax":154.303,"nonOperatingNet":-2.555,"netIncomeAttributable":502.849,"reportedEps":6.12,"weightedAverageShares":82.206,"shareholdersEquity":6134.774,"normalizedEps":null,"adjustments":[],"sourceIds":["saa-q3"],"claimIds":["saa-ytd"],"normalizationNote":"只列財報基本EPS，未推算各項業外損益的稅後歸母影響，故不填正常化EPS。"}],"qualitativeFlags":["control_scope"],"l2":{"status":"PASS","summary":"第三季營業利益261.136百萬元，加業外淨額3.760百萬元，等於稅前264.896百萬元；前三季同一橋接為662.154減2.555等於659.599百萬元。歸母淨利與合併本期淨利分列；期中財報為保留核閱結論，不延伸估值。","sourceIds":["saa-q3"],"claimIds":["saa-actual","saa-ytd"]},"valuation":{"epsBasis":"not_applicable","doubleCountChecked":true,"notes":"未對獲利做正常化調整，未給估值或預估，無重複扣除。"}}','963aa72925939fdafa04d4f45492d1f2ac34242c87488e260cc973f45822872f','2026-12-02')
ON CONFLICT(id) DO UPDATE SET report_id=excluded.report_id,company_id=excluded.company_id,as_of_date=excluded.as_of_date,review_status=excluded.review_status,l2_status=excluded.l2_status,payload_json=excluded.payload_json,payload_hash=excluded.payload_hash,updated_at=excluded.updated_at;


-- Remove stale rows only after all canonical rows have been upserted.

DELETE FROM research_financial_actuals WHERE company_id='saa-6438' AND id NOT IN ('saa-2026q3','saa-2026ytdq3');

DELETE FROM research_monthly_revenue WHERE company_id='saa-6438' AND id NOT IN ('saa-2025m1','saa-2025m2','saa-2025m3','saa-2025m4','saa-2025m5','saa-2025m6','saa-2025m7','saa-2025m8','saa-2025m9','saa-2025m10','saa-2025m11','saa-2025m12','saa-2026m01','saa-2026m02','saa-2026m03','saa-2026m04','saa-2026m05','saa-2026m06','saa-2026m07','saa-2026m08','saa-2026m09','saa-2026m10');

DELETE FROM research_segments WHERE company_id='saa-6438';

DELETE FROM research_forecasts WHERE company_id='saa-6438';

DELETE FROM research_capacity_events WHERE company_id='saa-6438';

DELETE FROM research_catalysts WHERE company_id='saa-6438';

DELETE FROM research_risks WHERE company_id='saa-6438';

DELETE FROM research_signal_rules WHERE company_id='saa-6438';

DELETE FROM research_signal_snapshots WHERE company_id='saa-6438';

DELETE FROM research_sources WHERE company_id='saa-6438' AND id NOT IN ('saa-q3','saa-2025-audit','saa-dec-correction','saa-2026-rev-twse','saa-mops-2026-01','saa-mops-2026-02','saa-mops-2026-03','saa-mops-2026-04','saa-mops-2026-05','saa-mops-2026-06','saa-mops-2026-07','saa-mops-2026-08','saa-mops-2026-09','saa-mops-2026-10','saa-mops-2025-01','saa-mops-2025-02','saa-mops-2025-03','saa-mops-2025-04','saa-mops-2025-05','saa-mops-2025-06','saa-mops-2025-07','saa-mops-2025-08','saa-mops-2025-09','saa-mops-2025-10','saa-mops-2025-11');

DELETE FROM research_reports WHERE company_id='saa-6438' AND id NOT IN ('saa-report-1');

DELETE FROM research_report_sections WHERE report_id='saa-report-1' AND id NOT IN ('saa-section-1','saa-section-2','saa-section-3','saa-section-5','saa-section-6','saa-report-1-dashboard');
