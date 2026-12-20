PRAGMA foreign_keys = ON;

INSERT INTO research_companies
(id,ticker,market,name,slug,sector,industry,currency,description,status,created_at,updated_at)
VALUES
('emc-2383','2383','TWSE','台光電','emc-2383',NULL,NULL,'TWD','官方財務證據與尚未完成的研究缺口彙整。','active','2026-12-18','2026-12-18')
ON CONFLICT(id) DO UPDATE SET ticker=excluded.ticker,market=excluded.market,name=excluded.name,slug=excluded.slug,sector=excluded.sector,industry=excluded.industry,currency=excluded.currency,description=excluded.description,status=excluded.status,created_at=excluded.created_at,updated_at=excluded.updated_at;

INSERT INTO research_financial_actuals
(id,company_id,period,fiscal_year,quarter,revenue,gross_profit,gross_margin,operating_income,operating_margin,net_income,net_margin,eps,source_note,created_at)
VALUES
('actual-2022fy','emc-2383','2022FY',2022,NULL,38672.549,9710.062,25.1084,6225.247,16.0973,5076.24,13.1262,15.24,'official; sources=emc-2023q4','2026-12-18'),
('actual-2023fy','emc-2383','2023FY',2023,NULL,41296.217,11332.715,27.4425,7345.991,17.7885,5488.309,13.2901,16.35,'official; sources=emc-2024q4,emc-2023q4','2026-12-18'),
('actual-2024fy','emc-2383','2024FY',2024,NULL,64376.727,17969.626,27.9132,12151.609,18.8758,9568.985,14.864,27.81,'official; sources=emc-2025q4,emc-2024q4','2026-12-18'),
('actual-2025fy','emc-2383','2025FY',2025,NULL,94260.578,28119.91,29.8321,19108.269,20.2718,14644.888,15.5366,41.67,'official; sources=emc-2025q4','2026-12-18'),
('actual-2025q1','emc-2383','2025Q1',2025,1,21680.064,6590.326,30.3981,4539.735,20.9397,3467.154,15.9924,10.01,'official; sources=emc-2026q1','2026-12-18'),
('actual-2025q2','emc-2383','2025Q2',2025,2,22507.694,6829.215,30.3417,4643.585,20.6311,3477.606,15.4507,10.02,'official; sources=emc-2026q2','2026-12-18'),
('actual-2025q3','emc-2383','2025Q3',2025,3,25145.642,7575.849,30.1279,4990.033,19.8445,3964.069,15.7644,11.19,'official; sources=emc-2026q3','2026-12-18'),
('actual-2026q1','emc-2383','2026Q1',2026,1,33067.261,9729.153,29.4223,7128.47,21.5575,5338.777,16.1452,14.9,'official; sources=emc-2026q1','2026-12-18'),
('actual-2026q2','emc-2383','2026Q2',2026,2,47275.194,16002.991,33.8507,12733.683,26.9352,9871.646,20.8812,27.55,'official; sources=emc-2026q2','2026-12-18'),
('actual-2026q3','emc-2383','2026Q3',2026,3,60884.539,22950.787,37.6956,18686.564,30.6918,14499.116,23.8141,40.47,'official; sources=emc-2026q3','2026-12-18')
ON CONFLICT(id) DO UPDATE SET company_id=excluded.company_id,period=excluded.period,fiscal_year=excluded.fiscal_year,quarter=excluded.quarter,revenue=excluded.revenue,gross_profit=excluded.gross_profit,gross_margin=excluded.gross_margin,operating_income=excluded.operating_income,operating_margin=excluded.operating_margin,net_income=excluded.net_income,net_margin=excluded.net_margin,eps=excluded.eps,source_note=excluded.source_note,created_at=excluded.created_at;

INSERT INTO research_monthly_revenue
(id,company_id,year,month,revenue,mom,yoy,created_at)
VALUES
('revenue-2026-11','emc-2383',2026,11,26512098,8.33,226.14,'2026-12-18')
ON CONFLICT(id) DO UPDATE SET company_id=excluded.company_id,year=excluded.year,month=excluded.month,revenue=excluded.revenue,mom=excluded.mom,yoy=excluded.yoy,created_at=excluded.created_at;

INSERT INTO research_risks
(id,company_id,title,impact,probability,status,notes,updated_at)
VALUES
('gap-1','emc-2383','修正版尚待獨立複核','仍須查核','已確認為本包待辦','待核對','此為資料與程序風險，不是股票投資評級。','2026-12-18'),
('gap-2','emc-2383','逐項稅額尚未核對','加分項缺證據，不作正常化 EPS 或估值依據','已確認為本包待辦','待核對','限制：未逐項核實業外稅額，不據以估算正常化 EPS、調整或估值。合併所得稅費用不等於各項目稅額。','2026-12-18'),
('gap-4','emc-2383','已實現／未實現拆分尚未核對','加分項缺證據，不作正常化 EPS 或估值依據','已確認為本包待辦','待核對','本報告未逐項核實已實現與未實現拆分；官方財報附註 2023 年 p.42–43、2024 年 p.48；不據此推算正常化 EPS 或估值。','2026-12-18'),
('gap-5','emc-2383','券商與整份報告仍待發布驗證','仍須查核','已確認為本包待辦','待核對','此為資料與程序風險，不是股票投資評級。','2026-12-18')
ON CONFLICT(id) DO UPDATE SET company_id=excluded.company_id,title=excluded.title,impact=excluded.impact,probability=excluded.probability,status=excluded.status,notes=excluded.notes,updated_at=excluded.updated_at;

INSERT INTO research_signal_snapshots
(id,company_id,as_of_date,metric,status,value_text,source_type,notes)
VALUES
('draft-evidence-status','emc-2383','2026-12-18','evidence_completeness','red','逐項稅額、已實現與未實現拆分未核實','research_inference',NULL)
ON CONFLICT(id) DO UPDATE SET company_id=excluded.company_id,as_of_date=excluded.as_of_date,metric=excluded.metric,status=excluded.status,value_text=excluded.value_text,source_type=excluded.source_type,notes=excluded.notes;

INSERT INTO research_sources
(id,company_id,source_type,source_group,source_title,published_date,url,file_name,notes,confidence)
VALUES
('emc-2026q1','emc-2383','official','台光電子材料股份有限公司','台光電 2026Q1 合併財報','2026-04-29','https://www.emctw.com/upload/media/New_Investors/Financial_Information/Quarterly_Results/Consolidated/CH/115/273512_115Q1_%E5%90%88%E4%BD%B5_%E5%AE%8C%E7%A8%BF%E8%B2%A1%E5%A0%B1_IMSv2-%E9%9B%BB%E5%AD%90%E6%9B%B8_IMSv1.pdf',NULL,'原始官方 PDF SHA-256：b301ce8515342d6c57bb1ba0b14603df69827188c2e149c47f477f8fec3559b3。頁碼為 PDF 實體頁序。機器擷取已完成，獨立來源核驗尚未執行。; accessed=2026-12-18; periods=2025Q1|2026Q1','medium'),
('emc-2025q4','emc-2383','official','台光電子材料股份有限公司','台光電 2025Q4 合併財報','2026-03-11','https://www.emctw.com/upload/media/New_Investors/Financial_Information/Quarterly_Results/Consolidated/CH/114/2025Q4.pdf',NULL,'原始官方 PDF SHA-256：631ba5e313a24a7787989ccda089f8638364b2d2e1e85afb0385644a5ef795f8。頁碼為 PDF 實體頁序。機器擷取已完成，獨立來源核驗尚未執行。; accessed=2026-12-18; periods=2024FY|2025FY','medium'),
('emc-2024q4','emc-2383','official','台光電子材料股份有限公司','台光電 2024Q4 合併財報','2025-02-25','https://www.emctw.com/upload/media/New_Investors/Financial_Information/Quarterly_Results/Consolidated/CH/113/2024Q4.pdf',NULL,'原始官方 PDF SHA-256：27fbfc3e587a473ddd6dd8a11bc2bbd871f73eeeff3eba825b90dcc49af25cea。頁碼為 PDF 實體頁序。機器擷取已完成，獨立來源核驗尚未執行。; accessed=2026-12-18; periods=2023FY|2024FY','medium'),
('emc-2023q4','emc-2383','official','台光電子材料股份有限公司','台光電 2023Q4 合併財報','2024-02-29','https://www.emctw.com/upload/media/New_Investors/Financial_Information/Quarterly_Results/Consolidated/CH/112/2023.pdf',NULL,'原始官方 PDF SHA-256：caa09236e7b3ce5b09e4fcf4153389db064a8e6e821ce32c0b5eb5e1c1975512。頁碼為 PDF 實體頁序。機器擷取已完成，獨立來源核驗尚未執行。; accessed=2026-12-18; periods=2022FY|2023FY','medium'),
('emc-2026q2','emc-2383','official','台光電子材料股份有限公司','台光電 2026Q2 合併財報','2026-07-29','https://www.emctw.com/upload/media/New_Investors/Financial_Information/Quarterly_Results/Consolidated/CH/115/273512_115Q2_%E5%90%88%E4%BD%B5_%E5%AE%8C%E7%A8%BF%E8%B2%A1%E5%A0%B1_IMSv1-%E9%9B%BB%E5%AD%90%E6%9B%B8_IMSv1.pdf',NULL,'原始官方 PDF SHA-256：245b41f9f54c9542ffac64141d546fde0f28d0537d9f36307028b081318e0f20。頁碼為 PDF 實體頁序。機器擷取已完成，獨立來源核驗尚未執行。; accessed=2026-12-18; periods=2025Q2|2025YTDQ2|2026Q2|2026YTDQ2','medium'),
('emc-2026q3','emc-2383','official','台光電子材料股份有限公司','台光電 2026Q3 合併財報','2026-10-28','https://www.emctw.com/upload/media/New_Investors/Financial_Information/Quarterly_Results/Consolidated/CH/115/115Q3_%E5%90%88%E4%BD%B5_%E5%AE%8C%E7%A8%BF%E8%B2%A1%E5%A0%B1_IMSv2-%E9%9B%BB%E5%AD%90%E6%9B%B8.pdf',NULL,'原始官方 PDF SHA-256：e96af666cc214d4ab2d54d101b65bf006cc56aaef8b720d1e4ed16c3457d4cd4。頁碼為 PDF 實體頁序。機器擷取已完成，獨立來源核驗尚未執行。; accessed=2026-12-18; periods=2025Q3|2025YTDQ3|2026Q3|2026YTDQ3','medium'),
('official-monthly-twse','emc-2383','official','臺灣證券交易所','每月營業收入彙總表',NULL,'https://openapi.twse.com.tw/v1/opendata/t187ap05_L',NULL,'官方月營收 JSON SHA-256：2b189d647b7f4b910a83b171246efbfb5f93e6c4007092a5eeddeaf43a70a219；出表日 2026-12-17，不當作公司申報日。; accessed=2026-12-18; periods=2026-11','medium')
ON CONFLICT(id) DO UPDATE SET company_id=excluded.company_id,source_type=excluded.source_type,source_group=excluded.source_group,source_title=excluded.source_title,published_date=excluded.published_date,url=excluded.url,file_name=excluded.file_name,notes=excluded.notes,confidence=excluded.confidence;

INSERT INTO research_reports
(id,company_id,title,slug,summary,thesis,status,version,html_path,pdf_path,created_at,updated_at,published_at)
VALUES
('emc-2383-draft','emc-2383','台光電 2383｜實績與預估','emc-2383','2026 年 11 月營收 26,512,098 千元，官方年初至今累計 192,211,817 千元。2026Q3 法定基本 EPS 40.47 元。淨利與淨利率採合併口徑；EPS 以歸母淨利為分子。','官方實績與券商預估分列。','published','0.1.0','/research/reports/emc-2383.html',NULL,'2026-12-18','2026-12-18','2026-12-20')
ON CONFLICT(id) DO UPDATE SET company_id=excluded.company_id,title=excluded.title,slug=excluded.slug,summary=excluded.summary,thesis=excluded.thesis,status=excluded.status,version=excluded.version,html_path=excluded.html_path,pdf_path=excluded.pdf_path,created_at=excluded.created_at,updated_at=excluded.updated_at,published_at=excluded.published_at;

INSERT INTO research_report_sections
(id,report_id,section_key,title,sort_order,content_json)
VALUES
('section-1','emc-2383-draft','section-1','研究摘要',1,'{"type":"summary","payloadRefs":["thesis"],"showSources":true}'),
('section-2','emc-2383-draft','section-2','法定實績與 EPS',2,'{"type":"financial-table","payloadRefs":["actuals"],"showSources":true}'),
('section-3','emc-2383-draft','section-3','盈餘品質與已定位稅前證據',3,'{"type":"bridge","payloadRefs":["earningsQuality","claims"],"showSources":true}'),
('section-4','emc-2383-draft','section-4','缺口與限制',4,'{"type":"catalysts-risks","payloadRefs":["risks"],"showSources":true}'),
('section-5','emc-2383-draft','section-5','官方來源',5,'{"type":"sources","payloadRefs":["sources"],"showSources":true}'),
('section-6','emc-2383-draft','section-6','後續查核',6,'{"type":"conclusion","payloadRefs":["thesis"],"showSources":true}'),
('emc-2383-draft-dashboard','emc-2383-draft','dashboard-config','Dashboard Config',0,'{"currentView":"2026Q3 法定基本 EPS 40.47 元。淨利採合併口徑。","verificationChain":["官方文件與 Hash","同期間 EPS 重算","未解缺口保留","本版待獨立複核"],"conclusion":"券商預估僅供情境參考。","forecastScenario":"broker-reference-sensitivity","headlineForecastYears":[],"focusMetric":{"field":"eps","label":"法定基本 EPS"},"monthlyRevenue":{"focusYear":2026,"cumulativeThroughMonth":11,"unitDivisor":1000,"unitLabel":"新台幣百萬元"},"cagrCards":[],"estimateNote":"共參考 6 份券商報告。三份可比樣本取中位數（至 12/16），不代表市場共識；一份日期取自 PDF 建檔。2028 年僅一份更新，不納入中位數。另三份較早報告只作背景：AI 伺服器與網通需求、玻纖布供給和同業報價、M9／ABF 滲透假設，均非公司財測。 同組中位數的一年預估增幅：137.19%，非歷史成長。","anonymousBrokerEps":{"asOf":"2026-12-16","rows":[{"fiscalYear":2026,"group":"domestic","sampleCount":3,"median":134.21},{"fiscalYear":2027,"group":"domestic","sampleCount":3,"median":318.33}]},"brokerEpsSensitivity":{"year":2027,"eps":[268.89,318.33,350.56],"multiples":[12,15,18],"note":"EPS 採三份可比券商樣本的最低值、中位數及最高值。12、15、18 倍為自行設定的敏感度假設，不是歷史區間、券商共識、目標價或投資建議。"}}')
ON CONFLICT(id) DO UPDATE SET report_id=excluded.report_id,section_key=excluded.section_key,title=excluded.title,sort_order=excluded.sort_order,content_json=excluded.content_json;

INSERT INTO research_earnings_quality
(id,report_id,company_id,as_of_date,review_status,l2_status,payload_json,payload_hash,updated_at)
VALUES
('emc-2383-draft-eq01','emc-2383-draft','emc-2383','2026-12-18','WARN','PARTIAL','{"standard":"EQ-01-v1","reviewStatus":"WARN","reviewer":"deterministic EQ-01 draft completeness check; independent review NOT_RUN","reviewedAt":"2026-12-18","coverageNote":"已核對可取得的法定數字與稅前橋接；逐項業外稅額、已實現與未實現拆分未核實，不估正常化 EPS。 14 期合併所得稅費用均以同期合併綜合損益表核對，與各業外項目稅額及歸母淨利分開。","periods":[{"id":"eq-2022fy","period":"2022FY","periodType":"annual","currency":"TWD","scale":"million","revenue":38672.549,"operatingIncome":6225.247,"nonOperatingNet":70.808,"pretaxIncome":6296.055,"incomeTax":1219.815,"netIncomeAttributable":5072.874,"reportedEps":15.24,"normalizedEps":null,"weightedAverageShares":332.918,"shareholdersEquity":null,"adjustments":[],"sourceIds":["emc-2023q4"],"claimIds":["eps-2022fy","bridge-2022fy"],"normalizationNote":"整體淨利分攤已勾稽；業外各項的稅額、歸母貢獻和已實現／未實現拆分未核實，不推算正常化 EPS。"},{"id":"eq-2023fy","period":"2023FY","periodType":"annual","currency":"TWD","scale":"million","revenue":41296.217,"operatingIncome":7345.991,"nonOperatingNet":73.557,"pretaxIncome":7419.548,"incomeTax":1931.239,"netIncomeAttributable":5488.309,"reportedEps":16.35,"normalizedEps":null,"weightedAverageShares":335.707,"shareholdersEquity":null,"adjustments":[],"sourceIds":["emc-2024q4","emc-2023q4"],"claimIds":["eps-2023fy","bridge-2023fy"],"normalizationNote":"整體淨利分攤已勾稽；業外各項的稅額、歸母貢獻和已實現／未實現拆分未核實，不推算正常化 EPS。"},{"id":"eq-2024fy","period":"2024FY","periodType":"annual","currency":"TWD","scale":"million","revenue":64376.727,"operatingIncome":12151.609,"nonOperatingNet":-18.678,"pretaxIncome":12132.931,"incomeTax":2563.946,"netIncomeAttributable":9578.449,"reportedEps":27.81,"normalizedEps":null,"weightedAverageShares":344.458,"shareholdersEquity":null,"adjustments":[],"sourceIds":["emc-2025q4","emc-2024q4"],"claimIds":["eps-2024fy","bridge-2024fy"],"normalizationNote":"整體淨利分攤已勾稽；業外各項的稅額、歸母貢獻和已實現／未實現拆分未核實，不推算正常化 EPS。"},{"id":"eq-2025fy","period":"2025FY","periodType":"annual","currency":"TWD","scale":"million","revenue":94260.578,"operatingIncome":19108.269,"nonOperatingNet":-232.133,"pretaxIncome":18876.136,"incomeTax":4231.248,"netIncomeAttributable":14648.907,"reportedEps":41.67,"normalizedEps":null,"weightedAverageShares":351.568,"shareholdersEquity":null,"adjustments":[],"sourceIds":["emc-2025q4"],"claimIds":["eps-2025fy","bridge-2025fy"],"normalizationNote":"整體淨利分攤已勾稽；業外各項的稅額、歸母貢獻和已實現／未實現拆分未核實，不推算正常化 EPS。"},{"id":"eq-2025q1","period":"2025Q1","periodType":"quarter","currency":"TWD","scale":"million","revenue":21680.064,"operatingIncome":4539.735,"nonOperatingNet":127.752,"pretaxIncome":4667.487,"incomeTax":1200.333,"netIncomeAttributable":3468.9,"reportedEps":10.01,"normalizedEps":null,"weightedAverageShares":346.66,"shareholdersEquity":null,"adjustments":[],"sourceIds":["emc-2026q1"],"claimIds":["eps-2025q1","bridge-2025q1"],"normalizationNote":"整體淨利分攤已勾稽；業外各項的稅額、歸母貢獻和已實現／未實現拆分未核實，不推算正常化 EPS。"},{"id":"eq-2025q2","period":"2025Q2","periodType":"quarter","currency":"TWD","scale":"million","revenue":22507.694,"operatingIncome":4643.585,"nonOperatingNet":-176.574,"pretaxIncome":4467.011,"incomeTax":989.405,"netIncomeAttributable":3477.879,"reportedEps":10.02,"normalizedEps":null,"weightedAverageShares":347.145,"shareholdersEquity":null,"adjustments":[],"sourceIds":["emc-2026q2"],"claimIds":["eps-2025q2","bridge-2025q2"],"normalizationNote":"整體淨利分攤已勾稽；業外各項的稅額、歸母貢獻和已實現／未實現拆分未核實，不推算正常化 EPS。"},{"id":"eq-2025q3","period":"2025Q3","periodType":"quarter","currency":"TWD","scale":"million","revenue":25145.642,"operatingIncome":4990.033,"nonOperatingNet":131.136,"pretaxIncome":5121.169,"incomeTax":1157.1,"netIncomeAttributable":3965.068,"reportedEps":11.19,"normalizedEps":null,"weightedAverageShares":354.41,"shareholdersEquity":null,"adjustments":[],"sourceIds":["emc-2026q3"],"claimIds":["eps-2025q3","bridge-2025q3"],"normalizationNote":"整體淨利分攤已勾稽；業外各項的稅額、歸母貢獻和已實現／未實現拆分未核實，不推算正常化 EPS。"},{"id":"eq-2025ytdq2","period":"2025YTDQ2","periodType":"ytd","currency":"TWD","scale":"million","revenue":44187.758,"operatingIncome":9183.32,"nonOperatingNet":-48.822,"pretaxIncome":9134.498,"incomeTax":2189.738,"netIncomeAttributable":6946.779,"reportedEps":20.03,"normalizedEps":null,"weightedAverageShares":346.902,"shareholdersEquity":null,"adjustments":[],"sourceIds":["emc-2026q2"],"claimIds":["eps-2025ytdq2","bridge-2025ytdq2"],"normalizationNote":"整體淨利分攤已勾稽；業外各項的稅額、歸母貢獻和已實現／未實現拆分未核實，不推算正常化 EPS。"},{"id":"eq-2025ytdq3","period":"2025YTDQ3","periodType":"ytd","currency":"TWD","scale":"million","revenue":69333.4,"operatingIncome":14173.353,"nonOperatingNet":82.314,"pretaxIncome":14255.667,"incomeTax":3346.838,"netIncomeAttributable":10911.847,"reportedEps":31.23,"normalizedEps":null,"weightedAverageShares":349.405,"shareholdersEquity":null,"adjustments":[],"sourceIds":["emc-2026q3"],"claimIds":["eps-2025ytdq3","bridge-2025ytdq3"],"normalizationNote":"整體淨利分攤已勾稽；業外各項的稅額、歸母貢獻和已實現／未實現拆分未核實，不推算正常化 EPS。"},{"id":"eq-2026q1","period":"2026Q1","periodType":"quarter","currency":"TWD","scale":"million","revenue":33067.261,"operatingIncome":7128.47,"nonOperatingNet":65.688,"pretaxIncome":7194.158,"incomeTax":1855.381,"netIncomeAttributable":5339.793,"reportedEps":14.9,"normalizedEps":null,"weightedAverageShares":358.321,"shareholdersEquity":null,"adjustments":[],"sourceIds":["emc-2026q1"],"claimIds":["eps-2026q1","bridge-2026q1"],"normalizationNote":"整體淨利分攤已勾稽；業外各項的稅額、歸母貢獻和已實現／未實現拆分未核實，不推算正常化 EPS。"},{"id":"eq-2026q2","period":"2026Q2","periodType":"quarter","currency":"TWD","scale":"million","revenue":47275.194,"operatingIncome":12733.683,"nonOperatingNet":51.568,"pretaxIncome":12785.251,"incomeTax":2913.605,"netIncomeAttributable":9873.398,"reportedEps":27.55,"normalizedEps":null,"weightedAverageShares":358.321,"shareholdersEquity":null,"adjustments":[],"sourceIds":["emc-2026q2"],"claimIds":["eps-2026q2","bridge-2026q2"],"normalizationNote":"整體淨利分攤已勾稽；業外各項的稅額、歸母貢獻和已實現／未實現拆分未核實，不推算正常化 EPS。"},{"id":"eq-2026q3","period":"2026Q3","periodType":"quarter","currency":"TWD","scale":"million","revenue":60884.539,"operatingIncome":18686.564,"nonOperatingNet":16.881,"pretaxIncome":18703.445,"incomeTax":4204.329,"netIncomeAttributable":14499.82,"reportedEps":40.47,"normalizedEps":null,"weightedAverageShares":358.321,"shareholdersEquity":null,"adjustments":[],"sourceIds":["emc-2026q3"],"claimIds":["eps-2026q3","bridge-2026q3"],"normalizationNote":"整體淨利分攤已勾稽；業外各項的稅額、歸母貢獻和已實現／未實現拆分未核實，不推算正常化 EPS。"},{"id":"eq-2026ytdq2","period":"2026YTDQ2","periodType":"ytd","currency":"TWD","scale":"million","revenue":80342.455,"operatingIncome":19862.153,"nonOperatingNet":117.256,"pretaxIncome":19979.409,"incomeTax":4768.986,"netIncomeAttributable":15213.191,"reportedEps":42.46,"normalizedEps":null,"weightedAverageShares":358.321,"shareholdersEquity":null,"adjustments":[],"sourceIds":["emc-2026q2"],"claimIds":["eps-2026ytdq2","bridge-2026ytdq2"],"normalizationNote":"整體淨利分攤已勾稽；業外各項的稅額、歸母貢獻和已實現／未實現拆分未核實，不推算正常化 EPS。"},{"id":"eq-2026ytdq3","period":"2026YTDQ3","periodType":"ytd","currency":"TWD","scale":"million","revenue":141226.994,"operatingIncome":38548.717,"nonOperatingNet":134.137,"pretaxIncome":38682.854,"incomeTax":8973.315,"netIncomeAttributable":29713.011,"reportedEps":82.92,"normalizedEps":null,"weightedAverageShares":358.321,"shareholdersEquity":null,"adjustments":[],"sourceIds":["emc-2026q3"],"claimIds":["eps-2026ytdq3","bridge-2026ytdq3"],"normalizationNote":"整體淨利分攤已勾稽；業外各項的稅額、歸母貢獻和已實現／未實現拆分未核實，不推算正常化 EPS。"}],"qualitativeFlags":[],"l2":{"status":"PARTIAL","summary":"業外穿透部分核實：2025Q2、2025Q3 稅前橋接已對照 2026Q2、2026Q3 官方財報的同期欄（各第 5 頁）。損益表整體淨利歸屬已另行勾稽；各業外項目稅額、歸母分配、已實現／未實現拆分及現金分類尚未核實，不推算正常化 EPS 或據此估值。","sourceIds":["emc-2026q2","emc-2026q3"],"claimIds":["bridge-2025q2","bridge-2025q3","evidence-gaps"],"verifiedPeriods":["2025Q2","2025Q3"],"unverifiedFields":["itemTax","parentAllocation","realization","cashClassification"]},"valuation":{"epsBasis":"not_applicable","doubleCountChecked":true,"notes":"未提出估值、目標價或正常化 EPS；無調整可重複扣減。"},"notes":"reviewedAt 為本次確定性機器檢查日期，不是獨立審查日期。未證明實現分類的稅前項目保留於 claims 與 normalizationNote，不假填 adjustments 的分類、稅額或 EPS 影響。"}','e15cf12d91da4c07e87444e0a29563f1027770d0e5eec0465ae06bf304e75695','2026-12-18')
ON CONFLICT(id) DO UPDATE SET report_id=excluded.report_id,company_id=excluded.company_id,as_of_date=excluded.as_of_date,review_status=excluded.review_status,l2_status=excluded.l2_status,payload_json=excluded.payload_json,payload_hash=excluded.payload_hash,updated_at=excluded.updated_at;


-- Remove stale rows only after all canonical rows have been upserted.

DELETE FROM research_financial_actuals WHERE company_id='emc-2383' AND id NOT IN ('actual-2022fy','actual-2023fy','actual-2024fy','actual-2025fy','actual-2025q1','actual-2025q2','actual-2025q3','actual-2026q1','actual-2026q2','actual-2026q3');

DELETE FROM research_monthly_revenue WHERE company_id='emc-2383' AND id NOT IN ('revenue-2026-11');

DELETE FROM research_segments WHERE company_id='emc-2383';

DELETE FROM research_forecasts WHERE company_id='emc-2383';

DELETE FROM research_capacity_events WHERE company_id='emc-2383';

DELETE FROM research_catalysts WHERE company_id='emc-2383';

DELETE FROM research_risks WHERE company_id='emc-2383' AND id NOT IN ('gap-1','gap-2','gap-4','gap-5');

DELETE FROM research_signal_rules WHERE company_id='emc-2383';

DELETE FROM research_signal_snapshots WHERE company_id='emc-2383' AND id NOT IN ('draft-evidence-status');

DELETE FROM research_sources WHERE company_id='emc-2383' AND id NOT IN ('emc-2026q1','emc-2025q4','emc-2024q4','emc-2023q4','emc-2026q2','emc-2026q3','official-monthly-twse');

DELETE FROM research_reports WHERE company_id='emc-2383' AND id NOT IN ('emc-2383-draft');

DELETE FROM research_report_sections WHERE report_id='emc-2383-draft' AND id NOT IN ('section-1','section-2','section-3','section-4','section-5','section-6','emc-2383-draft-dashboard');
