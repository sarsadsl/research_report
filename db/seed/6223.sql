PRAGMA foreign_keys = ON;

INSERT INTO research_companies
(id,ticker,market,name,slug,sector,industry,currency,description,status,created_at,updated_at)
VALUES
('mpi-6223','6223','TW','旺矽科技','mpi-6223',NULL,NULL,'TWD','提供探針卡、半導體測試與量測、光電自動化及溫度測試解決方案。','active','2026-12-16','2026-12-16')
ON CONFLICT(id) DO UPDATE SET ticker=excluded.ticker,market=excluded.market,name=excluded.name,slug=excluded.slug,sector=excluded.sector,industry=excluded.industry,currency=excluded.currency,description=excluded.description,status=excluded.status,created_at=excluded.created_at,updated_at=excluded.updated_at;

INSERT INTO research_financial_actuals
(id,company_id,period,fiscal_year,quarter,revenue,gross_profit,gross_margin,operating_income,operating_margin,net_income,net_margin,eps,source_note,created_at)
VALUES
('actual-2023fy','mpi-6223','2023FY',2023,NULL,8147.112,3897.063,47.83,1471.365,18.06,1311.899,16.1,13.92,'official; sources=mpi-2024fy','2026-12-16'),
('actual-2024fy','mpi-6223','2024FY',2024,NULL,10171.861,5560.97,54.67,2482.672,24.41,2301.359,22.62,24.42,'official; sources=mpi-2024fy,mpi-2025fy','2026-12-16'),
('actual-2025fy','mpi-6223','2025FY',2025,NULL,13371.181,7427.809,55.55,3774.54,28.23,3176.648,23.76,33.49,'official; sources=mpi-2025fy','2026-12-16'),
('actual-2025q2','mpi-6223','2025Q2',2025,2,3292.785,1919.274,58.29,1079.062,32.77,628.482,19.09,6.67,'official; sources=mpi-2026q2','2026-12-16'),
('actual-2025q3','mpi-6223','2025Q3',2025,3,3413.781,1822.436,53.38,895.873,26.24,876.674,25.68,9.3,'official; sources=mpi-2026q3,mpi-2025q4-deck','2026-12-16'),
('actual-2026q1','mpi-6223','2026Q1',2026,1,3933.067,2338.019,59.45,1273.01,32.37,1227.478,31.21,12.53,'official; sources=mpi-2026q1','2026-12-16'),
('actual-2026q2','mpi-6223','2026Q2',2026,2,5233.387,3054.851,58.37,1801.851,34.43,1523.821,29.12,15.55,'official; sources=mpi-2026q2','2026-12-16'),
('actual-2026q3','mpi-6223','2026Q3',2026,3,5904.063,3641.339,61.68,2276.298,38.55,1879.608,31.84,19.18,'official; sources=mpi-2026q3','2026-12-16')
ON CONFLICT(id) DO UPDATE SET company_id=excluded.company_id,period=excluded.period,fiscal_year=excluded.fiscal_year,quarter=excluded.quarter,revenue=excluded.revenue,gross_profit=excluded.gross_profit,gross_margin=excluded.gross_margin,operating_income=excluded.operating_income,operating_margin=excluded.operating_margin,net_income=excluded.net_income,net_margin=excluded.net_margin,eps=excluded.eps,source_note=excluded.source_note,created_at=excluded.created_at;

INSERT INTO research_monthly_revenue
(id,company_id,year,month,revenue,mom,yoy,created_at)
VALUES
('revenue-2026-11','mpi-6223',2026,11,2313103,3.64,79.64,'2026-12-16')
ON CONFLICT(id) DO UPDATE SET company_id=excluded.company_id,year=excluded.year,month=excluded.month,revenue=excluded.revenue,mom=excluded.mom,yoy=excluded.yoy,created_at=excluded.created_at;

INSERT INTO research_segments
(id,company_id,period,segment,revenue,share,is_estimate,created_at)
VALUES
('mpi-mix-probe','mpi-6223','2026Q3','探針卡',NULL,72.7,0,'2026-12-16'),
('mpi-mix-equipment','mpi-6223','2026Q3','半導體測試設備',NULL,25.4,0,'2026-12-16'),
('mpi-mix-other','mpi-6223','2026Q3','其他',NULL,1.9,0,'2026-12-16')
ON CONFLICT(id) DO UPDATE SET company_id=excluded.company_id,period=excluded.period,segment=excluded.segment,revenue=excluded.revenue,share=excluded.share,is_estimate=excluded.is_estimate,created_at=excluded.created_at;

INSERT INTO research_capacity_events
(id,company_id,event_date,label,equipment,technology,delta_units,base_units,expected_online_date,actual_online_date,status,notes)
VALUES
('mpi-hukou-phase1','mpi-6223',NULL,'湖口廠','廠房工程',NULL,NULL,NULL,NULL,NULL,'大事紀列為已動工','2024 年動工；此資料未確認投產日、機台數或出貨量。'),
('mpi-hukou-phase2','mpi-6223',NULL,'湖口二廠','自地委建',NULL,NULL,NULL,NULL,NULL,'工程案獲同意','仍須區分工程核准、完工驗收、機台進駐、良率和有效產能。')
ON CONFLICT(id) DO UPDATE SET company_id=excluded.company_id,event_date=excluded.event_date,label=excluded.label,equipment=excluded.equipment,technology=excluded.technology,delta_units=excluded.delta_units,base_units=excluded.base_units,expected_online_date=excluded.expected_online_date,actual_online_date=excluded.actual_online_date,status=excluded.status,notes=excluded.notes;

INSERT INTO research_catalysts
(id,company_id,title,impact,status,notes,updated_at)
VALUES
('mpi-cat-probe','mpi-6223','高階探針卡擴產是否轉為出貨','high','持續追蹤','以 MEMS／VPC 良率、稼動率和高階產品組合為驗收點；不能把規劃針數當作已實現。','2026-12-16'),
('mpi-cat-siph','mpi-6223','矽光子設備從驗證走向量產','high','持續追蹤','先看驗證至交付、再看客戶重複採購；設備存在不等於已有 CPO 量產收入。','2026-12-16'),
('mpi-cat-fab','mpi-6223','廠房投入與營運現金流','high','持續追蹤','追蹤施工、設備安裝、良率及自由現金流，非僅追蹤資本支出。','2026-12-16')
ON CONFLICT(id) DO UPDATE SET company_id=excluded.company_id,title=excluded.title,impact=excluded.impact,status=excluded.status,notes=excluded.notes,updated_at=excluded.updated_at;

INSERT INTO research_risks
(id,company_id,title,impact,probability,status,notes,updated_at)
VALUES
('gap-1','mpi-6223','完整稅後業外穿透未驗證','仍須查核','已確認為本包待辦','待核對','2025 Q3 稅前業外加總可核對：見旺矽 2025 Q3 原期合併財報 PDF 實體第 8 頁及第 50–51 頁（民國 114 年 7–9 月欄）。逐項稅額、歸母分攤和實現分類仍未驗證，不推算正常化 EPS 或估值。','2026-12-16'),
('gap-2','mpi-6223','整份報告需獨立審查','仍須查核','已確認為本包待辦','待核對','個別數字的複驗不代表整份報告已通過。','2026-12-16'),
('gap-3','mpi-6223','逐項稅額尚未核對','加分項缺證據，不作正常化 EPS 或估值依據','已確認為本包待辦','待核對','逐項稅額未驗證，不作正常化 EPS 或估值依據。','2026-12-16'),
('gap-4','mpi-6223','OFFICIAL_PROFILE_COVERAGE_NOT_RECONFIRMED','仍須查核','已確認為本包待辦','待核對','此為資料與程序風險，不是股票投資評級。','2026-12-16'),
('gap-5','mpi-6223','歸母與非控制權益分攤尚未核對','加分項缺證據，不作正常化 EPS 或估值依據','已確認為本包待辦','待核對','此為資料與程序風險，不是股票投資評級。','2026-12-16'),
('gap-6','mpi-6223','來源在截止日前可取得的證據尚未核對','仍須查核','已確認為本包待辦','待核對','此為資料與程序風險，不是股票投資評級。','2026-12-16'),
('gap-7','mpi-6223','已實現／未實現拆分尚未核對','加分項缺證據，不作正常化 EPS 或估值依據','已確認為本包待辦','待核對','此為資料與程序風險，不是股票投資評級。','2026-12-16')
ON CONFLICT(id) DO UPDATE SET company_id=excluded.company_id,title=excluded.title,impact=excluded.impact,probability=excluded.probability,status=excluded.status,notes=excluded.notes,updated_at=excluded.updated_at;

INSERT INTO research_signal_snapshots
(id,company_id,as_of_date,metric,status,value_text,source_type,notes)
VALUES
('draft-evidence-status','mpi-6223','2026-12-12','evidence_completeness','red','7 類待辦；獨立驗證未執行','research_inference',NULL)
ON CONFLICT(id) DO UPDATE SET company_id=excluded.company_id,as_of_date=excluded.as_of_date,metric=excluded.metric,status=excluded.status,value_text=excluded.value_text,source_type=excluded.source_type,notes=excluded.notes;

INSERT INTO research_sources
(id,company_id,source_type,source_group,source_title,published_date,url,file_name,notes,confidence)
VALUES
('mpi-2024fy','mpi-6223','official','旺矽科技','旺矽 2024 年合併財報',NULL,'https://www.mpi.com.tw/wp-content/uploads/2025/03/%E6%97%BA%E7%9F%BD113Q4%E5%90%88%E4%BD%B5%E4%B8%8A%E5%82%B3%E6%9C%AC.pdf',NULL,'原始官方 PDF SHA-256：d17edd46c2fa4e76aa06274d72af456760f8ec9171f07f383d64ed654ed2d4b0。頁碼為 PDF 實體頁序。原始資料已保存；整份報告的審查結果另列。; accessed=2026-12-12; periods=2023FY|2024FY','medium'),
('mpi-2025fy','mpi-6223','official','旺矽科技','旺矽 2025 年合併財報',NULL,'https://www.mpi.com.tw/wp-content/uploads/2026/03/%E6%97%BA%E7%9F%BD114.12%E5%90%88%E4%BD%B5%E8%B2%A1%E7%B0%BDIFRS%E6%AD%A3%E7%A8%BF.pdf',NULL,'原始官方 PDF SHA-256：e9d0a6ec7e455ca973d078827e1d9065169355cd1cb653b02a64ac4cae0e36c1。頁碼為 PDF 實體頁序。原始資料已保存；整份報告的審查結果另列。; accessed=2026-12-12; periods=2024FY|2025FY','medium'),
('mpi-2026q1','mpi-6223','official','旺矽科技','旺矽 2026 年第一季合併財報',NULL,'https://www.mpi.com.tw/wp-content/uploads/2026/05/%E6%97%BA%E7%9F%BD115.Q1%E5%90%88%E4%BD%B5%E8%B2%A1%E7%B0%BDIFRS%E6%AD%A3%E7%A8%BFV2.pdf',NULL,'原始官方 PDF SHA-256：0d39ce5657f0ab825dc59d7d7acabdf40b6bf6eb9ca9c327173984d60f7fdeaa。頁碼為 PDF 實體頁序。原始資料已保存；整份報告的審查結果另列。; accessed=2026-12-12; periods=2025Q1|2026Q1','medium'),
('mpi-2026q2','mpi-6223','official','旺矽科技','旺矽 2026 年第二季合併財報',NULL,'https://www.mpi.com.tw/wp-content/uploads/2026/08/%E6%97%BA%E7%9F%BD115.06%E5%90%88%E4%BD%B5%E8%B2%A1%E7%B0%BDIFRS%E4%B8%8A%E5%82%B3%E6%9C%AC.pdf',NULL,'原始官方 PDF SHA-256：cfd86c5ae1061b0406c87c95b63ff4e3fe9b0fb53ae95a9f857e41c88f57d265。頁碼為 PDF 實體頁序。原始資料已保存；整份報告的審查結果另列。; accessed=2026-12-12; periods=2025Q2|2025YTDQ2|2026Q2|2026YTDQ2','medium'),
('mpi-2026q3','mpi-6223','official','旺矽科技','旺矽 2026 年第三季合併財報',NULL,'https://www.mpi.com.tw/wp-content/uploads/2026/11/%E6%97%BA%E7%9F%BD115%E7%AC%AC%E4%B8%89%E5%AD%A3%E8%B2%A1%E5%A0%B1%E4%B8%8A%E5%82%B3%E6%9C%AC.pdf',NULL,'原始官方 PDF SHA-256：1a6ebabb1c93ee7882c4ae36734f001f8363c4af6d96964595a09f871ed1a3ed。頁碼為 PDF 實體頁序。原始資料已保存；整份報告的審查結果另列。; accessed=2026-12-12; periods=2025Q3|2025YTDQ3|2026Q3|2026YTDQ3','medium'),
('mpi-2025q4-deck','mpi-6223','official','旺矽科技','2025年度法說會簡報','2026-03-30','https://mopsov.twse.com.tw/nas/STR/622320260330M001.pdf',NULL,'原始官方 PDF SHA-256：a577ada326511a70b28c4a2391729c18c697ace0b3609f9c5e70e15588f8554a。頁碼為 PDF 實體頁序。原始資料已保存；整份報告的審查結果另列。; accessed=2026-12-12; periods=2025Q3|2025Q4','medium'),
('official-monthly-tpex','mpi-6223','official','證券櫃檯買賣中心','每月營業收入彙總表',NULL,'https://www.tpex.org.tw/openapi/v1/mopsfin_t187ap05_O',NULL,'官方月營收 JSON SHA-256：ff6e71112791152b11bf278e4e58da9c828cb0790bc926655045065bd61b2277；出表日 2026-12-12，不當作公司申報日。; accessed=2026-12-12; periods=2026-11','medium'),
('mpi-2025q1-original','mpi-6223','official','旺矽科技','旺矽 2025 Q1 原期合併財報',NULL,'https://www.mpi.com.tw/wp-content/uploads/2025/05/%E6%97%BA%E7%9F%BD114.Q1%E5%90%88%E4%BD%B5%E8%B2%A1%E7%B0%BDIFRS%E4%B8%8A%E5%82%B3%E6%9C%AC.pdf',NULL,'公司原期財報；查核使用 PDF 實體頁 51。; accessed=2026-12-15; periods=2025Q1','high'),
('mpi-2025q3-original','mpi-6223','official','旺矽科技','旺矽 2025 Q3 原期合併財報',NULL,'https://www.mpi.com.tw/wp-content/uploads/2025/11/%E6%97%BA%E7%9F%BD114.09%E5%90%88%E4%BD%B5%E8%B2%A1%E7%B0%BDIFRS%E4%B8%8A%E5%82%B3%E6%9C%AC.pdf',NULL,'公司原期財報；查核使用 PDF 實體頁 8, 50, 51。; accessed=2026-12-15; periods=2025Q3','high'),
('mpi-2026q3-ir','mpi-6223','official','旺矽科技','旺矽 2026 年第三季法說簡報',NULL,'https://www.mpi.com.tw/wp-content/uploads/2026/11/20261117%E9%BA%A5%E6%A0%BC%E7%90%86_MPI_2026-Q3-Results_CH_2pages.pdf',NULL,'簡報印刷頁 2：當季產品類別占比。; accessed=2026-12-16; periods=2026Q3','high'),
('mpi-history','mpi-6223','official','旺矽科技','旺矽大事紀',NULL,'https://www.mpi.com.tw/about/chronology/',NULL,'湖口廠動工、併購與事業部整合。; accessed=2026-12-16; periods=2024|2025|2026','high'),
('mpi-audit','mpi-6223','official','旺矽科技','旺矽審計委員會決議',NULL,'https://www.mpi.com.tw/investors-relationship/audit-committee/',NULL,'湖口二廠自地委建案；記錄通過，不代表投產。; accessed=2026-12-16; periods=2025','high'),
('mpi-siph','mpi-6223','official','旺矽科技','旺矽 TS3000-DS 產品資料',NULL,'https://www.mpi.com.tw/ast/engineering-probe-systems/mpi-automated-systems/ts3000-ds-probe-systems/',NULL,'矽光子晶圓雙面探測與光學對位用途，不是量產訂單。; accessed=2026-12-16; periods=2026','high'),
('mpi-probes-esg','mpi-6223','official','旺矽科技','旺矽 2024 年永續報告',NULL,'https://www.mpi.com.tw/wp-content/uploads/2025/08/2024-%E6%97%BA%E7%9F%BD%E7%A7%91%E6%8A%80%E6%B0%B8%E7%BA%8C%E5%A0%B1%E5%91%8A%E6%9B%B8.pdf',NULL,'產品營運、歷史市場範圍、設備分類；歷史競爭資料不外推。; accessed=2026-12-16; periods=2024','high')
ON CONFLICT(id) DO UPDATE SET company_id=excluded.company_id,source_type=excluded.source_type,source_group=excluded.source_group,source_title=excluded.source_title,published_date=excluded.published_date,url=excluded.url,file_name=excluded.file_name,notes=excluded.notes,confidence=excluded.confidence;

INSERT INTO research_reports
(id,company_id,title,slug,summary,thesis,status,version,html_path,pdf_path,created_at,updated_at,published_at)
VALUES
('mpi-6223-draft','mpi-6223','旺矽（6223）完整研究｜探針卡與設備成長','mpi-6223','旺矽 2026Q3 基本 EPS 19.18 元，法說揭露探針卡與設備為兩大收入來源。研究把既有實績、獨立券商預估、擴產驗收點及估值口徑分開。','看高階探針卡放量能否轉化為利潤，以及矽光子設備是否從驗證走到重複訂單。','published','0.2.1-derived-preview','/research/reports/mpi-6223.html',NULL,'2026-12-16','2026-12-16','2026-12-16')
ON CONFLICT(id) DO UPDATE SET company_id=excluded.company_id,title=excluded.title,slug=excluded.slug,summary=excluded.summary,thesis=excluded.thesis,status=excluded.status,version=excluded.version,html_path=excluded.html_path,pdf_path=excluded.pdf_path,created_at=excluded.created_at,updated_at=excluded.updated_at,published_at=excluded.published_at;

INSERT INTO research_report_sections
(id,report_id,section_key,title,sort_order,content_json)
VALUES
('mpi-full-s1','mpi-6223-draft','mpi-full-s1','研究摘要',1,'{"type":"summary","payloadRefs":["thesis"],"showSources":true}'),
('mpi-full-s2','mpi-6223-draft','mpi-full-s2','法定財務與基本 EPS',2,'{"type":"financial-table","payloadRefs":["actuals"],"showSources":true}'),
('mpi-full-s3','mpi-6223-draft','mpi-full-s3','產品組合與競爭',3,'{"type":"bar-chart","payloadRefs":["segments"],"showSources":true}'),
('mpi-full-s4','mpi-6223-draft','mpi-full-s4','券商預估與估值口徑',4,'{"type":"scenario-table","payloadRefs":["forecasts"],"showSources":false}'),
('mpi-full-s5','mpi-6223-draft','mpi-full-s5','09｜設備與擴產進度',5,'{"type":"capacity","payloadRefs":["capacity"],"showSources":true}'),
('mpi-full-s6','mpi-6223-draft','mpi-full-s6','催化劑與風險',6,'{"type":"catalysts-risks","payloadRefs":["catalysts","risks"],"showSources":true}'),
('mpi-full-s7','mpi-6223-draft','mpi-full-s7','業外警報與原文限制',7,'{"type":"bridge","payloadRefs":["earningsQuality","claims"],"showSources":true}'),
('mpi-full-s8','mpi-6223-draft','mpi-full-s8','公開官方來源',8,'{"type":"sources","payloadRefs":["sources"],"showSources":true}'),
('mpi-full-s9','mpi-6223-draft','mpi-full-s9','追蹤重點',9,'{"type":"conclusion","payloadRefs":["thesis"],"showSources":true}'),
('mpi-6223-draft-dashboard','mpi-6223-draft','dashboard-config','Dashboard Config',0,'{"currentView":"探針卡是主要收入，設備與光測是另一條成長路徑；兩者驗證節奏不同。","verificationChain":["官方文件與 Hash","同期間 EPS 重算","未解缺口保留","整份報告審查結果另列"],"conclusion":"先看高階探針卡的良率及毛利，再看設備訂單轉收入；擴產進度與估值不宜混為一談。","forecastScenario":"broker-eps-snapshot","headlineForecastYears":[],"focusMetric":{"field":"eps","label":"法定基本 EPS"},"monthlyRevenue":{"focusYear":2026,"cumulativeThroughMonth":11,"unitDivisor":1000,"unitLabel":"新台幣百萬元"},"cagrCards":[],"estimateNote":"券商預估採截至 2026/11/24 的第三季後可比樣本，每家留一版。內資各年 n=2；外資有較早資料，但本期沒有確認到第三季後同口徑樣本，不列數值。這是有限樣本，不是市場共識。調整後及完全稀釋 EPS 不混入。","anonymousBrokerEps":{"asOf":"2026-11-24","rows":[{"fiscalYear":2026,"group":"domestic","sampleCount":2,"median":68.35},{"fiscalYear":2026,"group":"foreign","sampleCount":0,"median":null},{"fiscalYear":2027,"group":"domestic","sampleCount":2,"median":113.22},{"fiscalYear":2027,"group":"foreign","sampleCount":0,"median":null},{"fiscalYear":2028,"group":"domestic","sampleCount":2,"median":169.43},{"fiscalYear":2028,"group":"foreign","sampleCount":0,"median":null}]},"marketShareNote":"比較同類產品：FormFactor、Technoprobe 是探針卡比較對象；設備則須對照量產點測、研發量測或溫控的同一用途。歷史市調範圍與期間不同，不推算 2026 市占或排名。","brokerReview":[{"period":"研究來源與時點","reports":["Drive 在本次限定搜尋範圍擷取 56 份 PDF；12 份同檔重複，另 4 組為同次預估的不同版本／摘要。15 家有可識別的各自研究，不能把 15 家都當作第三季後預估。","外資研究用於理解過往預期與競爭情境，仍須核對截止日和 EPS 基礎。單一外資報告不等於外資共識。"],"assessment":"主矩陣僅用最新且同期間、同類型年度盈餘預估；早期或不同口徑另列為脈絡。"},{"period":"產品、需求與設備","reports":["券商觀察聚焦 AI ASIC／高效能運算帶動高階探針卡，與矽光子測試需求；量產節奏依平台與認證而異。","探針卡擴產與客製化有機會提高供應，但設備的客戶驗證、進廠和出貨不是同一件事。"],"assessment":"財務交叉點：用 Q3 分布與毛利率檢查本業，再用公告、資本支出與自由現金流檢查實現。"},{"period":"估值方法與限制","reports":["券商估值有單一會計年度、跨期盈餘及剩餘收益等不同錨點；目標價的報告日、評價基準與估值模型不能混用。","本報告不把不同估值基礎的目標價平均，也不拿尚未驗證的業外調整反推本益比。"],"assessment":"另外用較早、同為 2027 年一般稅後 EPS 口徑的券商估值刻度做敏感度算例，不是現時合理價或目標價。"}],"brokerDerived":{"group":"domestic","currency":"TWD","cutoff":"2026-11-24","cagr":{"startYear":2026,"endYear":2028,"sampleCount":2,"baseEps":68.35,"endEps":169.43,"years":2,"percent":57.44},"valuation":{"fiscalYear":2027,"sampleCount":2,"eps":113.22,"referenceMonth":"2026-08","referenceSampleCount":1,"purpose":"sensitivity_not_target","rows":[{"multiple":45,"impliedPrice":5094.9},{"multiple":50,"impliedPrice":5661},{"multiple":55,"impliedPrice":6227.1}]},"limitations":"成長率來自同兩家券商的同口徑年度預估，非法定實績或市場共識。估值刻度取自較早一份以 2027 年一般稅後 EPS 為基礎的券商報告，與本期兩家 EPS 樣本分開；僅是敏感度算例，不是當前市場倍數、目標價或合理價。未使用業外正常化 EPS。"}}')
ON CONFLICT(id) DO UPDATE SET report_id=excluded.report_id,section_key=excluded.section_key,title=excluded.title,sort_order=excluded.sort_order,content_json=excluded.content_json;

INSERT INTO research_earnings_quality
(id,report_id,company_id,as_of_date,review_status,l2_status,payload_json,payload_hash,updated_at)
VALUES
('mpi-6223-draft-eq01','mpi-6223-draft','mpi-6223','2026-12-16','WARN','PARTIAL','{"standard":"EQ-01-v1","reviewStatus":"WARN","reviewer":"deterministic EQ-01 draft completeness check; independent review NOT_RUN","reviewedAt":"2026-12-12","coverageNote":"可核對 2025 Q3 稅前業外加總。其餘稅前橋接及逐項稅額、歸母分攤和實現分類仍有未驗證項目，不估填正常化 EPS 或估值。","periods":[{"id":"eq-2023fy","period":"2023FY","periodType":"annual","currency":"TWD","scale":"million","revenue":null,"operatingIncome":null,"nonOperatingNet":null,"pretaxIncome":null,"incomeTax":null,"netIncomeAttributable":1311.899,"reportedEps":13.92,"normalizedEps":null,"weightedAverageShares":94.231,"shareholdersEquity":null,"adjustments":[],"sourceIds":["mpi-2024fy"],"claimIds":["eps-2023fy","component-2023fy-fx"],"normalizationNote":"逐項稅額、歸母分攤及實現狀態未確認；不估填正常化 EPS，也不以有效稅率代理項目稅額。 已定位匯兌稅前 25.362 百萬元；僅列為證據，未完成分類與調整。"},{"id":"eq-2024fy","period":"2024FY","periodType":"annual","currency":"TWD","scale":"million","revenue":null,"operatingIncome":null,"nonOperatingNet":null,"pretaxIncome":null,"incomeTax":null,"netIncomeAttributable":2301.359,"reportedEps":24.42,"normalizedEps":null,"weightedAverageShares":94.231,"shareholdersEquity":null,"adjustments":[],"sourceIds":["mpi-2024fy","mpi-2025fy"],"claimIds":["eps-2024fy","component-2024fy-fx"],"normalizationNote":"逐項稅額、歸母分攤及實現狀態未確認；不估填正常化 EPS，也不以有效稅率代理項目稅額。 已定位匯兌稅前 150.22 百萬元；僅列為證據，未完成分類與調整。"},{"id":"eq-2025fy","period":"2025FY","periodType":"annual","currency":"TWD","scale":"million","revenue":null,"operatingIncome":null,"nonOperatingNet":null,"pretaxIncome":null,"incomeTax":null,"netIncomeAttributable":3176.648,"reportedEps":33.49,"normalizedEps":null,"weightedAverageShares":94.847,"shareholdersEquity":null,"adjustments":[],"sourceIds":["mpi-2025fy"],"claimIds":["eps-2025fy","component-2025fy-fx"],"normalizationNote":"逐項稅額、歸母分攤及實現狀態未確認；不估填正常化 EPS，也不以有效稅率代理項目稅額。 已定位匯兌稅前 -25.77 百萬元；僅列為證據，未完成分類與調整。"},{"id":"eq-2025q1","period":"2025Q1","periodType":"quarter","currency":"TWD","scale":"million","revenue":null,"operatingIncome":null,"nonOperatingNet":null,"pretaxIncome":null,"incomeTax":null,"netIncomeAttributable":723.732,"reportedEps":7.68,"normalizedEps":null,"weightedAverageShares":94.231,"shareholdersEquity":null,"adjustments":[],"sourceIds":["mpi-2026q1","mpi-2025q1-original"],"claimIds":["component-2025q1-fvpl","component-2025q1-fx"],"normalizationNote":"逐項稅額、歸母分攤及實現狀態未確認；不估填正常化 EPS，也不以有效稅率代理項目稅額。 已定位FVPL稅前 -24.5 百萬元；僅列為證據，未完成分類與調整。 已定位匯兌稅前 66.259 百萬元；僅列為證據，未完成分類與調整。"},{"id":"eq-2025q2","period":"2025Q2","periodType":"quarter","currency":"TWD","scale":"million","revenue":null,"operatingIncome":null,"nonOperatingNet":null,"pretaxIncome":null,"incomeTax":null,"netIncomeAttributable":628.482,"reportedEps":6.67,"normalizedEps":null,"weightedAverageShares":94.218,"shareholdersEquity":null,"adjustments":[],"sourceIds":["mpi-2026q2"],"claimIds":["eps-2025q2","component-2025q2-fvpl","component-2025q2-fx"],"normalizationNote":"逐項稅額、歸母分攤及實現狀態未確認；不估填正常化 EPS，也不以有效稅率代理項目稅額。 已定位FVPL稅前 29.614 百萬元；僅列為證據，未完成分類與調整。 已定位匯兌稅前 -364.864 百萬元；僅列為證據，未完成分類與調整。"},{"id":"eq-2025q3","period":"2025Q3","periodType":"quarter","currency":"TWD","scale":"million","revenue":3413.781,"operatingIncome":null,"nonOperatingNet":156.941,"pretaxIncome":1052.814,"incomeTax":null,"netIncomeAttributable":876.674,"reportedEps":9.3,"normalizedEps":null,"weightedAverageShares":94.281,"shareholdersEquity":null,"adjustments":[],"sourceIds":["mpi-2026q3","mpi-2025q4-deck","mpi-2025q3-original"],"claimIds":["eps-2025q3","bridge-2025q3","component-2025q3-fvpl","component-2025q3-fx"],"normalizationNote":"稅前業外 156.941 百萬元可勾稽，FVPL 38.743 與匯兌 113.840 已含於其他利益及損失，不重複加總。逐項稅額及歸母分攤未驗證。"},{"id":"eq-2025q4","period":"2025Q4","periodType":"quarter","currency":"TWD","scale":"million","revenue":3835.917,"operatingIncome":959.261,"nonOperatingNet":188.237,"pretaxIncome":1147.498,"incomeTax":199.738,"netIncomeAttributable":947.76,"reportedEps":9.81,"normalizedEps":null,"weightedAverageShares":null,"shareholdersEquity":null,"adjustments":[],"sourceIds":["mpi-2025q4-deck","mpi-2025fy","mpi-2025q3-original"],"claimIds":["bridge-2025q4","mpi-2025q4-l2-pretax"],"normalizationNote":"逐項稅額、歸母分攤及實現狀態未確認；不估填正常化 EPS，也不以有效稅率代理項目稅額。"},{"id":"eq-2025ytdq2","period":"2025YTDQ2","periodType":"ytd","currency":"TWD","scale":"million","revenue":null,"operatingIncome":null,"nonOperatingNet":null,"pretaxIncome":null,"incomeTax":null,"netIncomeAttributable":1352.214,"reportedEps":14.35,"normalizedEps":null,"weightedAverageShares":94.224,"shareholdersEquity":null,"adjustments":[],"sourceIds":["mpi-2026q2"],"claimIds":["eps-2025ytdq2","component-2025ytdq2-fvpl","component-2025ytdq2-fx"],"normalizationNote":"財報第 52 頁民國 114 年 1–6 月欄（2025 上半年）：FVPL +5.114、匯兌 −298.605 百萬元。只列稅前證據，未驗證逐項稅額。"},{"id":"eq-2025ytdq3","period":"2025YTDQ3","periodType":"ytd","currency":"TWD","scale":"million","revenue":null,"operatingIncome":null,"nonOperatingNet":null,"pretaxIncome":null,"incomeTax":null,"netIncomeAttributable":2228.888,"reportedEps":23.65,"normalizedEps":null,"weightedAverageShares":94.243,"shareholdersEquity":null,"adjustments":[],"sourceIds":["mpi-2026q3"],"claimIds":["eps-2025ytdq3","component-2025ytdq3-fvpl","component-2025ytdq3-fx"],"normalizationNote":"逐項稅額、歸母分攤及實現狀態未確認；不估填正常化 EPS，也不以有效稅率代理項目稅額。 已定位FVPL稅前 43.857 百萬元；僅列為證據，未完成分類與調整。 已定位匯兌稅前 -184.765 百萬元；僅列為證據，未完成分類與調整。"},{"id":"eq-2026q1","period":"2026Q1","periodType":"quarter","currency":"TWD","scale":"million","revenue":null,"operatingIncome":null,"nonOperatingNet":null,"pretaxIncome":null,"incomeTax":null,"netIncomeAttributable":1227.478,"reportedEps":12.53,"normalizedEps":null,"weightedAverageShares":97.981,"shareholdersEquity":null,"adjustments":[],"sourceIds":["mpi-2026q1"],"claimIds":["eps-2026q1","component-2026q1-fvpl","component-2026q1-fx"],"normalizationNote":"逐項稅額、歸母分攤及實現狀態未確認；不估填正常化 EPS，也不以有效稅率代理項目稅額。 已定位FVPL稅前 -0.319 百萬元；僅列為證據，未完成分類與調整。 已定位匯兌稅前 127.712 百萬元；僅列為證據，未完成分類與調整。"},{"id":"eq-2026q2","period":"2026Q2","periodType":"quarter","currency":"TWD","scale":"million","revenue":null,"operatingIncome":null,"nonOperatingNet":null,"pretaxIncome":null,"incomeTax":null,"netIncomeAttributable":1523.821,"reportedEps":15.55,"normalizedEps":null,"weightedAverageShares":97.981,"shareholdersEquity":null,"adjustments":[],"sourceIds":["mpi-2026q2"],"claimIds":["eps-2026q2","component-2026q2-fvpl","component-2026q2-fx"],"normalizationNote":"逐項稅額、歸母分攤及實現狀態未確認；不估填正常化 EPS，也不以有效稅率代理項目稅額。 已定位FVPL稅前 -3.595 百萬元；僅列為證據，未完成分類與調整。 已定位匯兌稅前 59.553 百萬元；僅列為證據，未完成分類與調整。"},{"id":"eq-2026q3","period":"2026Q3","periodType":"quarter","currency":"TWD","scale":"million","revenue":null,"operatingIncome":null,"nonOperatingNet":null,"pretaxIncome":null,"incomeTax":null,"netIncomeAttributable":1879.608,"reportedEps":19.18,"normalizedEps":null,"weightedAverageShares":97.981,"shareholdersEquity":null,"adjustments":[],"sourceIds":["mpi-2026q3"],"claimIds":["eps-2026q3","component-2026q3-fvpl","component-2026q3-fx"],"normalizationNote":"逐項稅額、歸母分攤及實現狀態未確認；不估填正常化 EPS，也不以有效稅率代理項目稅額。 已定位FVPL稅前 -10.448 百萬元；僅列為證據，未完成分類與調整。 已定位匯兌稅前 40.235 百萬元；僅列為證據，未完成分類與調整。"},{"id":"eq-2026ytdq2","period":"2026YTDQ2","periodType":"ytd","currency":"TWD","scale":"million","revenue":null,"operatingIncome":null,"nonOperatingNet":null,"pretaxIncome":null,"incomeTax":null,"netIncomeAttributable":2751.299,"reportedEps":28.08,"normalizedEps":null,"weightedAverageShares":97.981,"shareholdersEquity":null,"adjustments":[],"sourceIds":["mpi-2026q2"],"claimIds":["eps-2026ytdq2","component-2026ytdq2-fvpl","component-2026ytdq2-fx"],"normalizationNote":"逐項稅額、歸母分攤及實現狀態未確認；不估填正常化 EPS，也不以有效稅率代理項目稅額。 已定位FVPL稅前 -3.914 百萬元；僅列為證據，未完成分類與調整。 已定位匯兌稅前 187.265 百萬元；僅列為證據，未完成分類與調整。"},{"id":"eq-2026ytdq3","period":"2026YTDQ3","periodType":"ytd","currency":"TWD","scale":"million","revenue":null,"operatingIncome":null,"nonOperatingNet":null,"pretaxIncome":null,"incomeTax":null,"netIncomeAttributable":4630.907,"reportedEps":47.26,"normalizedEps":null,"weightedAverageShares":97.981,"shareholdersEquity":null,"adjustments":[],"sourceIds":["mpi-2026q3"],"claimIds":["eps-2026ytdq3","component-2026ytdq3-fvpl","component-2026ytdq3-fx"],"normalizationNote":"逐項稅額、歸母分攤及實現狀態未確認；不估填正常化 EPS，也不以有效稅率代理項目稅額。 已定位FVPL稅前 -14.362 百萬元；僅列為證據，未完成分類與調整。 已定位匯兌稅前 227.5 百萬元；僅列為證據，未完成分類與調整。"}],"qualitativeFlags":[],"l2":{"status":"PARTIAL","summary":"業外穿透部分核實：2025 Q4 稅前勾稽與附註歸因已核對；逐項稅額、歸母分攤、實現與現金分類未核實，不推算正常化 EPS 或據此估值。","sourceIds":["mpi-2025q4-deck","mpi-2025fy","mpi-2025q3-original"],"claimIds":["mpi-2025q4-l2-pretax","evidence-gaps"],"verifiedPeriods":["2025Q4"],"unverifiedFields":["itemTax","parentAllocation","realization","cashClassification"]},"valuation":{"epsBasis":"not_applicable","doubleCountChecked":true,"notes":"未提出估值、目標價或正常化 EPS；無調整可重複扣減。"},"notes":"reviewedAt 為本次確定性機器檢查日期，不是獨立審查日期。未證明實現分類的稅前項目保留於 claims 與 normalizationNote，不假填 adjustments 的分類、稅額或 EPS 影響。"}','e8109fbfab1f71449bc5d548e853415fc4d80c18e01afb7c901a6311dd312c5e','2026-12-16')
ON CONFLICT(id) DO UPDATE SET report_id=excluded.report_id,company_id=excluded.company_id,as_of_date=excluded.as_of_date,review_status=excluded.review_status,l2_status=excluded.l2_status,payload_json=excluded.payload_json,payload_hash=excluded.payload_hash,updated_at=excluded.updated_at;


-- Remove stale rows only after all canonical rows have been upserted.

DELETE FROM research_financial_actuals WHERE company_id='mpi-6223' AND id NOT IN ('actual-2023fy','actual-2024fy','actual-2025fy','actual-2025q2','actual-2025q3','actual-2026q1','actual-2026q2','actual-2026q3');

DELETE FROM research_monthly_revenue WHERE company_id='mpi-6223' AND id NOT IN ('revenue-2026-11');

DELETE FROM research_segments WHERE company_id='mpi-6223' AND id NOT IN ('mpi-mix-probe','mpi-mix-equipment','mpi-mix-other');

DELETE FROM research_forecasts WHERE company_id='mpi-6223';

DELETE FROM research_capacity_events WHERE company_id='mpi-6223' AND id NOT IN ('mpi-hukou-phase1','mpi-hukou-phase2');

DELETE FROM research_catalysts WHERE company_id='mpi-6223' AND id NOT IN ('mpi-cat-probe','mpi-cat-siph','mpi-cat-fab');

DELETE FROM research_risks WHERE company_id='mpi-6223' AND id NOT IN ('gap-1','gap-2','gap-3','gap-4','gap-5','gap-6','gap-7');

DELETE FROM research_signal_rules WHERE company_id='mpi-6223';

DELETE FROM research_signal_snapshots WHERE company_id='mpi-6223' AND id NOT IN ('draft-evidence-status');

DELETE FROM research_sources WHERE company_id='mpi-6223' AND id NOT IN ('mpi-2024fy','mpi-2025fy','mpi-2026q1','mpi-2026q2','mpi-2026q3','mpi-2025q4-deck','official-monthly-tpex','mpi-2025q1-original','mpi-2025q3-original','mpi-2026q3-ir','mpi-history','mpi-audit','mpi-siph','mpi-probes-esg');

DELETE FROM research_reports WHERE company_id='mpi-6223' AND id NOT IN ('mpi-6223-draft');

DELETE FROM research_report_sections WHERE report_id='mpi-6223-draft' AND id NOT IN ('mpi-full-s1','mpi-full-s2','mpi-full-s3','mpi-full-s4','mpi-full-s5','mpi-full-s6','mpi-full-s7','mpi-full-s8','mpi-full-s9','mpi-6223-draft-dashboard');
