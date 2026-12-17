PRAGMA foreign_keys = ON;

INSERT INTO research_companies
(id,ticker,market,name,slug,sector,industry,currency,description,status,created_at,updated_at)
VALUES
('delta-2308','2308','TW','台達電','delta-2308','電子零組件／電力管理','電源供應／資料中心電力基礎建設／液冷','TWD','台達電子從事電源供應、電子零組件、資料中心電力與散熱、自動化及交通相關業務。','active','2026-12-17','2026-12-17')
ON CONFLICT(id) DO UPDATE SET ticker=excluded.ticker,market=excluded.market,name=excluded.name,slug=excluded.slug,sector=excluded.sector,industry=excluded.industry,currency=excluded.currency,description=excluded.description,status=excluded.status,created_at=excluded.created_at,updated_at=excluded.updated_at;

INSERT INTO research_financial_actuals
(id,company_id,period,fiscal_year,quarter,revenue,gross_profit,gross_margin,operating_income,operating_margin,net_income,net_margin,eps,source_note,created_at)
VALUES
('delta-a-2025FY','delta-2308','2025FY',2025,NULL,554885.168,190156.558,34.27,83932.074,15.13,60108.399,10.83,23.14,'official; sources=delta-official-2025fy','2026-12-17'),
('delta-a-2025Q4','delta-2308','2025Q4',2025,4,161613,55903,34.59,26418,16.35,17323.689,10.72,6.67,'official; sources=delta-official-2025fy,delta-official-2025q3-comparative,delta-official-q4-deck','2026-12-17'),
('delta-a-2026Q1','delta-2308','2026Q1',2026,1,159352.652,58960.871,37,28417.303,17.83,20555.591,12.9,7.91,'official; sources=delta-official-2026q1','2026-12-17'),
('delta-a-2026Q2','delta-2308','2026Q2',2026,2,183256.08,65307.95,35.63,30570.042,16.68,25135.64,13.72,9.68,'official; sources=delta-official-2026q2','2026-12-17'),
('delta-a-2026Q3','delta-2308','2026Q3',2026,3,197058.804,67154.634,34.08,32620.13,16.55,23494.595,11.92,9.04,'official; sources=delta-official-2026q3','2026-12-17'),
('delta-a-2026YTD','delta-2308','2026YTD',2026,NULL,539667.536,191423.455,35.47,91607.475,16.97,69185.826,12.82,26.64,'official; sources=delta-official-2026q3','2026-12-17')
ON CONFLICT(id) DO UPDATE SET company_id=excluded.company_id,period=excluded.period,fiscal_year=excluded.fiscal_year,quarter=excluded.quarter,revenue=excluded.revenue,gross_profit=excluded.gross_profit,gross_margin=excluded.gross_margin,operating_income=excluded.operating_income,operating_margin=excluded.operating_margin,net_income=excluded.net_income,net_margin=excluded.net_margin,eps=excluded.eps,source_note=excluded.source_note,created_at=excluded.created_at;

INSERT INTO research_monthly_revenue
(id,company_id,year,month,revenue,mom,yoy,created_at)
VALUES
('delta-m-01','delta-2308',2026,1,49675,-7.5,32.9,'2026-12-17'),
('delta-m-02','delta-2308',2026,2,49897,0.4,31,'2026-12-17'),
('delta-m-03','delta-2308',2026,3,59780,19.8,37.6,'2026-12-17'),
('delta-m-04','delta-2308',2026,4,58692,-1.8,43.9,'2026-12-17'),
('delta-m-05','delta-2308',2026,5,58962,0.5,43.7,'2026-12-17'),
('delta-m-06','delta-2308',2026,6,65603,11.3,55.4,'2026-12-17'),
('delta-m-07','delta-2308',2026,7,67073,2.2,47.7,'2026-12-17'),
('delta-m-08','delta-2308',2026,8,64586,-3.7,34.9,'2026-12-17'),
('delta-m-09','delta-2308',2026,9,65400,1.3,14.6,'2026-12-17'),
('delta-m-10','delta-2308',2026,10,74666,14.2,30.1,'2026-12-17'),
('delta-m-11','delta-2308',2026,11,71959,-3.6,42.4,'2026-12-17')
ON CONFLICT(id) DO UPDATE SET company_id=excluded.company_id,year=excluded.year,month=excluded.month,revenue=excluded.revenue,mom=excluded.mom,yoy=excluded.yoy,created_at=excluded.created_at;

INSERT INTO research_catalysts
(id,company_id,title,impact,status,notes,updated_at)
VALUES
('delta-catalysts-1','delta-2308','需求是否持續','high','watch','看月營收與下一季財報，不由月營收直接推定 EPS。','2026-12-17'),
('delta-catalysts-2','delta-2308','獲利是否跟上出貨','high','watch','查毛利與營業利益能否跟上營收。','2026-12-17'),
('delta-catalysts-3','delta-2308','現金轉換改善','high','watch','看應收、存貨、營業現金流與資本支出。','2026-12-17')
ON CONFLICT(id) DO UPDATE SET company_id=excluded.company_id,title=excluded.title,impact=excluded.impact,status=excluded.status,notes=excluded.notes,updated_at=excluded.updated_at;

INSERT INTO research_risks
(id,company_id,title,impact,probability,status,notes,updated_at)
VALUES
('delta-risks-1','delta-2308','營收與獲利不同步','high','high','watch','組合或成本變化可能壓低毛利，不能把放量直接視為獲利增加。','2026-12-17'),
('delta-risks-2','delta-2308','個別產品出貨缺披露','high','high','watch','不把技術進度或送樣當成量產收入。','2026-12-17'),
('delta-risks-3','delta-2308','資本支出與周轉','high','high','watch','持續追蹤資本支出及營運資金是否壓縮現金流。','2026-12-17'),
('delta-risks-4','delta-2308','歷史券商估計失效','high','high','watch','春季預估無法代表第三季財報後的市場共識。','2026-12-17')
ON CONFLICT(id) DO UPDATE SET company_id=excluded.company_id,title=excluded.title,impact=excluded.impact,probability=excluded.probability,status=excluded.status,notes=excluded.notes,updated_at=excluded.updated_at;

INSERT INTO research_sources
(id,company_id,source_type,source_group,source_title,published_date,url,file_name,notes,confidence)
VALUES
('delta-official-2025fy','delta-2308','official','Delta Electronics','Delta Electronics consolidated financial statements 2025FY',NULL,'https://filecenter.deltaww.com/ir/download/financial_report/Q4%202025_eng_%20Consolidated%20Financial%20Report.pdf',NULL,'Issuer financial statements; original bytes SHA-256: c2e8b47cccbc5188376e635791b1f42a68f996290fcce104d669cf799b5ee006. EPS note PDF p. 85. Source may be a filing mirror.; accessed=2026-12-13; periods=2025FY','high'),
('delta-official-2026q1','delta-2308','official','Delta Electronics','Delta Electronics consolidated financial statements 2026Q1',NULL,'https://filecenter.deltaww.com/ir/download/financial_report/Q1%202026_eng_%20Consolidated%20Financial%20Report.pdf',NULL,'Issuer financial statements; original bytes SHA-256: 76a54e006d5646acb282cbb4902e94a0faa9a74de08f119577348a14d9502186. EPS note PDF p. 58. Source may be a filing mirror.; accessed=2026-12-13; periods=2026Q1','high'),
('delta-official-2026q2','delta-2308','official','Delta Electronics','Delta Electronics consolidated financial statements 2026Q2',NULL,'https://filecenter.deltaww.com/ir/download/financial_report/Q22026_chi_Consolidated%20Financial%20Report.pdf',NULL,'Issuer financial statements; original bytes SHA-256: 838b88e3b21639a122a4cdd88d87fe1bb3b185592d603184d65e5a955402ed08. EPS note PDF p. 61. Source may be a filing mirror.; accessed=2026-12-13; periods=2026Q2','high'),
('delta-official-2026q3','delta-2308','official','Delta Electronics','Delta Electronics consolidated financial statements 2026Q3',NULL,'https://cdn.financialreports.eu/financialreports/media/filings/52000/2026/RNS/52000_rns_2026-10-29_dbd4c897-07a3-4adf-81df-c2adafe7e370.pdf',NULL,'Issuer financial statements; original bytes SHA-256: 44cd29062fb7c9ca054f9f2943b0ef351d3c55dca2eaf45ff40f91920b985628. EPS note PDF p. 64. Source may be a filing mirror.; accessed=2026-12-13; periods=2026Q3|2026YTD','high'),
('delta-official-2024fy','delta-2308','official','Delta Electronics','Delta Electronics consolidated financial statements 2024FY',NULL,'https://filecenter.deltaww.com/ir/download/financial_report/Q42024_eng_Consolidated%20Financial%20Report.pdf',NULL,'Issuer financial statements; original bytes SHA-256: fd4de597dc9d255fd27daa85e27d7123dba0211e5e3dc30c3128636717dbf555. EPS note PDF p. 80.; accessed=2026-12-13; periods=2023FY|2024FY','high'),
('delta-official-2025q3-comparative','delta-2308','official','Delta Electronics','2025 Q3 reviewed financial statements, PDF p. 53 and 61',NULL,'https://filecenter.deltaww.com/ir/download/financial_report/Q3%202025_chi_%20Consolidated%20Financial%20Report.pdf',NULL,'本檔原始涵蓋 2025 年第三季及前三季；第四季是全年減前三季的重算值，另以公司第四季法說核對，不是此份文件直接揭露。; accessed=2026-12-13; periods=2025Q3|2025YTD','high'),
('delta-official-q4-deck','delta-2308','official','Delta Electronics','2025 Q4 analyst meeting, PDF p. 10: disclosed 6.67 and approx. 2,598 million shares',NULL,'https://filecenter.deltaww.com/ir/download/calendar/4Q25_Analyst%20Meeting.pdf',NULL,'Original PDF SHA-256 fd6781cec4f6ca72964fdc25c05b0adcb0df489e19cbaba4290984be3e50765d; joint evidence with full-year audited filing for derived Q4 values.; accessed=2026-12-13; periods=2025Q4','high'),
('delta-q3-issuer-release','delta-2308','official','台達電子','台達電子 2026 第三季財報公告','2026-10-28','https://www.deltaww.com/en-US/company/insights-stories/stories/41195',NULL,'公司公開揭露。; accessed=2026-12-17; periods=2026Q3','high'),
('delta-2026m01','delta-2308','official','台達電子','台達電子 2026 年 1 月合併營收公告','2026-02-09','https://filecenter.deltaww.com/ir/download/monthly_revenues/202601_CH.pdf',NULL,'公司公開揭露。; accessed=2026-12-17; periods=2026-01','high'),
('delta-2026m02','delta-2308','official','台達電子','台達電子 2026 年 2 月合併營收公告','2026-03-09','https://filecenter.deltaww.com/ir/download/monthly_revenues/202602_CH.pdf',NULL,'公司公開揭露。; accessed=2026-12-17; periods=2026-02','high'),
('delta-2026m03','delta-2308','official','台達電子','台達電子 2026 年 3 月合併營收公告','2026-04-09','https://filecenter.deltaww.com/ir/download/monthly_revenues/202603_CH.pdf',NULL,'公司公開揭露。; accessed=2026-12-17; periods=2026-03','high'),
('delta-2026m04','delta-2308','official','台達電子','台達電子 2026 年 4 月合併營收公告','2026-05-08','https://filecenter.deltaww.com/ir/download/monthly_revenues/202604_CH.pdf',NULL,'公司公開揭露。; accessed=2026-12-17; periods=2026-04','high'),
('delta-2026m05','delta-2308','official','台達電子','台達電子 2026 年 5 月合併營收公告','2026-06-09','https://filecenter.deltaww.com/ir/download/monthly_revenues/202605_CH.pdf',NULL,'公司公開揭露。; accessed=2026-12-17; periods=2026-05','high'),
('delta-2026m06','delta-2308','official','台達電子','台達電子 2026 年 6 月合併營收公告','2026-07-09','https://filecenter.deltaww.com/ir/download/monthly_revenues/202606_CH.pdf',NULL,'公司公開揭露。; accessed=2026-12-17; periods=2026-06','high'),
('delta-2026m07','delta-2308','official','台達電子','台達電子 2026 年 7 月合併營收公告','2026-08-10','https://filecenter.deltaww.com/ir/download/monthly_revenues/202607_CH.pdf',NULL,'公司公開揭露。; accessed=2026-12-17; periods=2026-07','high'),
('delta-2026m08','delta-2308','official','台達電子','台達電子 2026 年 8 月合併營收公告','2026-09-09','https://filecenter.deltaww.com/ir/download/monthly_revenues/202608_CH.pdf',NULL,'公司公開揭露。; accessed=2026-12-17; periods=2026-08','high'),
('delta-2026m09','delta-2308','official','台達電子','台達電子 2026 年 9 月合併營收公告','2026-10-12','https://filecenter.deltaww.com/ir/download/monthly_revenues/202609_CH.pdf',NULL,'公司公開揭露。; accessed=2026-12-17; periods=2026-09','high'),
('delta-2026m10','delta-2308','official','台達電子','台達電子 2026 年 10 月合併營收公告','2026-11-09','https://filecenter.deltaww.com/ir/download/monthly_revenues/202610_CH.pdf',NULL,'公司公開揭露。; accessed=2026-12-17; periods=2026-10','high'),
('delta-2026m11','delta-2308','official','台達電子','台達電子 2026 年 11 月合併營收公告','2026-12-09','https://filecenter.deltaww.com/ir/download/monthly_revenues/202611_CH.pdf',NULL,'公司公開揭露。; accessed=2026-12-17; periods=2026-11','high')
ON CONFLICT(id) DO UPDATE SET company_id=excluded.company_id,source_type=excluded.source_type,source_group=excluded.source_group,source_title=excluded.source_title,published_date=excluded.published_date,url=excluded.url,file_name=excluded.file_name,notes=excluded.notes,confidence=excluded.confidence;

INSERT INTO research_reports
(id,company_id,title,slug,summary,thesis,status,version,html_path,pdf_path,created_at,updated_at,published_at)
VALUES
('delta-report-20261113-draft','delta-2308','台達電（2308）｜AI 電源、財報品質與歷史預估','delta-2308','2026 年第三季基本 EPS 9.04 元；11 月合併營收 719.59 億元，年增 42.4%。','營收規模擴大不代表毛利率同步上升。後續應同時看毛利、營業利益和營業現金流，確認放量是否轉成獲利與現金。','published','0.3.0','/research/reports/delta-2308.html',NULL,'2026-12-17','2026-12-17','2026-12-17')
ON CONFLICT(id) DO UPDATE SET company_id=excluded.company_id,title=excluded.title,slug=excluded.slug,summary=excluded.summary,thesis=excluded.thesis,status=excluded.status,version=excluded.version,html_path=excluded.html_path,pdf_path=excluded.pdf_path,created_at=excluded.created_at,updated_at=excluded.updated_at,published_at=excluded.published_at;

INSERT INTO research_report_sections
(id,report_id,section_key,title,sort_order,content_json)
VALUES
('delta-sec-1','delta-report-20261113-draft','delta-sec-1','投資主張與已公布實績',1,'{"type":"summary","payloadRefs":["thesis","signalSnapshots"],"showSources":true}'),
('delta-sec-2','delta-report-20261113-draft','delta-sec-2','財務摘要',2,'{"type":"kpi-grid","payloadRefs":["actuals","forecasts"],"showSources":true}'),
('delta-sec-3','delta-report-20261113-draft','delta-sec-3','盈餘品質與業外',3,'{"type":"financial-table","payloadRefs":["actuals","earningsQuality"],"showSources":true}'),
('delta-sec-4','delta-report-20261113-draft','delta-sec-4','歷月合併營收',4,'{"type":"bar-chart","payloadRefs":["monthlyRevenue"],"showSources":true}'),
('delta-sec-5','delta-report-20261113-draft','delta-sec-5','營收與獲利率',5,'{"type":"line-chart","payloadRefs":["actuals"],"showSources":true}'),
('delta-sec-6','delta-report-20261113-draft','delta-sec-6','歷史券商預估與實績分流',6,'{"type":"scenario-table","payloadRefs":["forecasts"],"showSources":true}'),
('delta-sec-7','delta-report-20261113-draft','delta-sec-7','產業觀察',7,'{"type":"capacity","payloadRefs":["capacity"],"showSources":true}'),
('delta-sec-8','delta-report-20261113-draft','delta-sec-8','後續查證清單',8,'{"type":"signals","payloadRefs":["signalSnapshots"],"showSources":true}'),
('delta-sec-9','delta-report-20261113-draft','delta-sec-9','催化劑與下行風險',9,'{"type":"catalysts-risks","payloadRefs":["catalysts","risks"],"showSources":true}'),
('delta-sec-10','delta-report-20261113-draft','delta-sec-10','公開來源與樣本口徑',10,'{"type":"sources","payloadRefs":["sources"],"showSources":true}'),
('delta-sec-11','delta-report-20261113-draft','delta-sec-11','研究結論',11,'{"type":"conclusion","payloadRefs":["thesis"],"showSources":true}'),
('delta-report-20261113-draft-dashboard','delta-report-20261113-draft','dashboard-config','Dashboard Config',0,'{"currentView":"2026 年第三季基本 EPS 9.04 元；11 月合併營收 719.59 億元，年增 42.4%。","currentThesis":"營收規模擴大不代表毛利率同步上升。後續應同時看毛利、營業利益和營業現金流，確認放量是否轉成獲利與現金。","verificationChain":["已公布營收","毛利與營益率","現金流驗證","歷史預估校準"],"conclusion":"11 月營收年增、月減；公司最新已公布基本 EPS 與歷史券商預估分開呈現。後續以財報現金流與營益能否跟上營收驗證成長品質。","forecastScenario":"public-disclosures-only","headlineForecastYears":[],"focusMetric":{"field":"grossMargin","label":"毛利率"},"monthlyRevenue":{"focusYear":2026,"cumulativeThroughMonth":11,"unitDivisor":100,"unitLabel":"億元"},"cagrCards":[],"estimateNote":"2026 年 4 月底至 5 月初的歷史樣本：共參考 6 份獨立券商報告，其中 4 家內資的同口徑預估納入矩陣；2 份外資供產業或不同口徑對照，不混入。35 和 40 倍是當時兩份同年倍數，37.5 為試算中點。不代表目前共識，不是目標價，亦不是當前合理價。","anonymousBrokerEps":{"asOf":"2026-05-04","rows":[{"fiscalYear":2026,"group":"domestic","sampleCount":4,"median":42.87},{"fiscalYear":2027,"group":"domestic","sampleCount":4,"median":68.79}]},"brokerDerived":{"currency":"TWD","group":"domestic","cutoff":"2026-05-04","limitations":"2026 年 4 月底至 5 月初的歷史樣本：共參考 6 份獨立券商報告，其中 4 家內資的同口徑預估納入矩陣；2 份外資供產業或不同口徑對照，不混入。35 和 40 倍是當時兩份同年倍數，37.5 為試算中點。不代表目前共識，不是目標價，亦不是當前合理價。","cagr":{"startYear":2026,"endYear":2027,"years":1,"sampleCount":4,"baseEps":42.87,"endEps":68.79,"percent":60.46},"valuation":{"fiscalYear":2027,"eps":68.79,"sampleCount":4,"referenceMonth":"2026-05","referenceSampleCount":2,"purpose":"sensitivity_not_target","rows":[{"multiple":35,"impliedPrice":2407.65},{"multiple":37.5,"impliedPrice":2579.63},{"multiple":40,"impliedPrice":2751.6}]}}}')
ON CONFLICT(id) DO UPDATE SET report_id=excluded.report_id,section_key=excluded.section_key,title=excluded.title,sort_order=excluded.sort_order,content_json=excluded.content_json;

INSERT INTO research_earnings_quality
(id,report_id,company_id,as_of_date,review_status,l2_status,payload_json,payload_hash,updated_at)
VALUES
('delta-report-20261113-draft-eq01','delta-report-20261113-draft','delta-2308','2026-12-17','WARN','PARTIAL','{"standard":"EQ-01-v1","reviewStatus":"WARN","reviewer":"正式驗證流程","reviewedAt":"2026-12-17","coverageNote":"財報可核計的合併損益與基本 EPS 已列。業外明細、歸屬與現金流的未核部分不視為已通過，也不換算正常化 EPS。","periods":[{"id":"delta-eq-2023FY","period":"2023FY","periodType":"annual","revenue":null,"operatingIncome":40949.837,"nonOperatingNet":7692.274,"pretaxIncome":48642.111,"incomeTax":null,"netIncomeAttributable":33392.665,"reportedEps":12.86,"currency":"TWD","scale":"million","normalizedEps":null,"weightedAverageShares":2597.543,"shareholdersEquity":null,"adjustments":[],"sourceIds":["delta-official-2024fy"],"claimIds":["delta-claim-quality"],"normalizationNote":"公開財報金額以新台幣百萬元；業外穿透與稅後歸屬未完整，不推算正常化 EPS。"},{"id":"delta-eq-2024FY","period":"2024FY","periodType":"annual","revenue":421148,"operatingIncome":47651.768,"nonOperatingNet":3663.86,"pretaxIncome":51315.628,"incomeTax":null,"netIncomeAttributable":35228.577,"reportedEps":13.56,"currency":"TWD","scale":"million","normalizedEps":null,"weightedAverageShares":2597.543,"shareholdersEquity":null,"adjustments":[],"sourceIds":["delta-official-2025fy","delta-official-2024fy"],"claimIds":["delta-claim-quality"],"normalizationNote":"公開財報金額以新台幣百萬元；業外穿透與稅後歸屬未完整，不推算正常化 EPS。"},{"id":"delta-eq-2025FY","period":"2025FY","periodType":"annual","revenue":554885.168,"operatingIncome":83932.074,"nonOperatingNet":3933.922,"pretaxIncome":87865.996,"incomeTax":19929.688,"netIncomeAttributable":60108.399,"reportedEps":23.14,"currency":"TWD","scale":"million","normalizedEps":null,"weightedAverageShares":2597.543,"shareholdersEquity":null,"adjustments":[],"sourceIds":["delta-official-2025fy"],"claimIds":["delta-claim-quality"],"normalizationNote":"公開財報金額以新台幣百萬元；業外穿透與稅後歸屬未完整，不推算正常化 EPS。"},{"id":"delta-eq-2025Q4","period":"2025Q4","periodType":"quarter","revenue":161613,"operatingIncome":26418,"nonOperatingNet":-770,"pretaxIncome":25649,"incomeTax":6011,"netIncomeAttributable":17323.689,"reportedEps":6.67,"currency":"TWD","scale":"million","normalizedEps":null,"weightedAverageShares":2597.543,"shareholdersEquity":null,"adjustments":[],"sourceIds":["delta-official-2025fy","delta-official-2025q3-comparative","delta-official-q4-deck"],"claimIds":["delta-claim-quality"],"normalizationNote":"公開財報金額以新台幣百萬元；業外穿透與稅後歸屬未完整，不推算正常化 EPS。"},{"id":"delta-eq-2026Q1","period":"2026Q1","periodType":"quarter","revenue":159352.652,"operatingIncome":28417.303,"nonOperatingNet":2675.52,"pretaxIncome":31092.823,"incomeTax":7258.274,"netIncomeAttributable":20555.591,"reportedEps":7.91,"currency":"TWD","scale":"million","normalizedEps":null,"weightedAverageShares":2597.543,"shareholdersEquity":null,"adjustments":[],"sourceIds":["delta-official-2026q1"],"claimIds":["delta-claim-quality"],"normalizationNote":"公開財報金額以新台幣百萬元；業外穿透與稅後歸屬未完整，不推算正常化 EPS。"},{"id":"delta-eq-2026Q2","period":"2026Q2","periodType":"quarter","revenue":183256.08,"operatingIncome":30570.042,"nonOperatingNet":4429.572,"pretaxIncome":34999.614,"incomeTax":7830.563,"netIncomeAttributable":25135.64,"reportedEps":9.68,"currency":"TWD","scale":"million","normalizedEps":null,"weightedAverageShares":2597.543,"shareholdersEquity":null,"adjustments":[],"sourceIds":["delta-official-2026q2"],"claimIds":["delta-claim-quality"],"normalizationNote":"公開財報金額以新台幣百萬元；業外穿透與稅後歸屬未完整，不推算正常化 EPS。"},{"id":"delta-eq-2026Q3","period":"2026Q3","periodType":"quarter","revenue":197058.804,"operatingIncome":32620.13,"nonOperatingNet":1046.363,"pretaxIncome":33666.493,"incomeTax":7608.253,"netIncomeAttributable":23494.595,"reportedEps":9.04,"currency":"TWD","scale":"million","normalizedEps":null,"weightedAverageShares":2597.543,"shareholdersEquity":null,"adjustments":[],"sourceIds":["delta-official-2026q3"],"claimIds":["delta-claim-quality"],"normalizationNote":"公開財報金額以新台幣百萬元；業外穿透與稅後歸屬未完整，不推算正常化 EPS。"},{"id":"delta-eq-2026YTD","period":"2026YTD","periodType":"ytd","revenue":539667.536,"operatingIncome":91607.475,"nonOperatingNet":8151.455,"pretaxIncome":99758.93,"incomeTax":22697.09,"netIncomeAttributable":69185.826,"reportedEps":26.64,"currency":"TWD","scale":"million","normalizedEps":null,"weightedAverageShares":2597.543,"shareholdersEquity":318197.309,"adjustments":[],"sourceIds":["delta-official-2026q3"],"claimIds":["delta-claim-quality"],"normalizationNote":"公開財報金額以新台幣百萬元；業外穿透與稅後歸屬未完整，不推算正常化 EPS。"}],"qualitativeFlags":[],"l2":{"status":"PARTIAL","summary":"業外穿透部分核實：已核對指定年度和近三季營業利益加業外等於稅前淨利。各科目稅負、歸母分攤、已實現及現金流分類尚未逐筆核實；不推算正常化 EPS 或據此估值。","verifiedPeriods":["2023FY","2024FY","2026Q1","2026Q2","2026Q3"],"unverifiedFields":["itemTax","parentAllocation","realization","cashClassification"],"sourceIds":["delta-official-2024fy","delta-official-2026q1","delta-official-2026q2","delta-official-2026q3"],"claimIds":["delta-claim-quality"]},"valuation":{"epsBasis":"not_applicable","doubleCountChecked":true,"notes":"不提供歷史 EPS 正常化或當前合理價；另外展示有資料日期的券商預估敏感度。"},"notes":"2026Q2金融資產評價、信用減損及2025Q4資產減損待附註級逐項核對。已掌握損益表總數但三年全部調整及OCF未完成，不計算正常化EPS；不宣稱EQ-01 PASS。"}','596d3f743dc98040f50709efa944ef0cf92072a6e950232c01b38d51f931ff9b','2026-12-17')
ON CONFLICT(id) DO UPDATE SET report_id=excluded.report_id,company_id=excluded.company_id,as_of_date=excluded.as_of_date,review_status=excluded.review_status,l2_status=excluded.l2_status,payload_json=excluded.payload_json,payload_hash=excluded.payload_hash,updated_at=excluded.updated_at;


-- Remove stale rows only after all canonical rows have been upserted.

DELETE FROM research_financial_actuals WHERE company_id='delta-2308' AND id NOT IN ('delta-a-2025FY','delta-a-2025Q4','delta-a-2026Q1','delta-a-2026Q2','delta-a-2026Q3','delta-a-2026YTD');

DELETE FROM research_monthly_revenue WHERE company_id='delta-2308' AND id NOT IN ('delta-m-01','delta-m-02','delta-m-03','delta-m-04','delta-m-05','delta-m-06','delta-m-07','delta-m-08','delta-m-09','delta-m-10','delta-m-11');

DELETE FROM research_segments WHERE company_id='delta-2308';

DELETE FROM research_forecasts WHERE company_id='delta-2308';

DELETE FROM research_capacity_events WHERE company_id='delta-2308';

DELETE FROM research_catalysts WHERE company_id='delta-2308' AND id NOT IN ('delta-catalysts-1','delta-catalysts-2','delta-catalysts-3');

DELETE FROM research_risks WHERE company_id='delta-2308' AND id NOT IN ('delta-risks-1','delta-risks-2','delta-risks-3','delta-risks-4');

DELETE FROM research_signal_rules WHERE company_id='delta-2308';

DELETE FROM research_signal_snapshots WHERE company_id='delta-2308';

DELETE FROM research_sources WHERE company_id='delta-2308' AND id NOT IN ('delta-official-2025fy','delta-official-2026q1','delta-official-2026q2','delta-official-2026q3','delta-official-2024fy','delta-official-2025q3-comparative','delta-official-q4-deck','delta-q3-issuer-release','delta-2026m01','delta-2026m02','delta-2026m03','delta-2026m04','delta-2026m05','delta-2026m06','delta-2026m07','delta-2026m08','delta-2026m09','delta-2026m10','delta-2026m11');

DELETE FROM research_reports WHERE company_id='delta-2308' AND id NOT IN ('delta-report-20261113-draft');

DELETE FROM research_report_sections WHERE report_id='delta-report-20261113-draft' AND id NOT IN ('delta-sec-1','delta-sec-2','delta-sec-3','delta-sec-4','delta-sec-5','delta-sec-6','delta-sec-7','delta-sec-8','delta-sec-9','delta-sec-10','delta-sec-11','delta-report-20261113-draft-dashboard');
