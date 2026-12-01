PRAGMA foreign_keys = ON;

INSERT INTO research_companies
(id,ticker,market,name,slug,sector,industry,currency,description,status,created_at,updated_at)
VALUES
('nanya-pcb-8046','8046','TW','南亞電路板','nanya-pcb-8046','電子零組件','IC載板／ABF、BT與印刷電路板','TWD','台灣PCB與IC載板供應商，產品包括傳統PCB、HDI、Rigid-Flex、ABF與PP載板；研究聚焦伺服器及交換器需求如何轉化為有效產能、產品組合、營業獲利與現金流。','active','2026-12-02','2026-12-02')
ON CONFLICT(id) DO UPDATE SET ticker=excluded.ticker,market=excluded.market,name=excluded.name,slug=excluded.slug,sector=excluded.sector,industry=excluded.industry,currency=excluded.currency,description=excluded.description,status=excluded.status,created_at=excluded.created_at,updated_at=excluded.updated_at;

INSERT INTO research_financial_actuals
(id,company_id,period,fiscal_year,quarter,revenue,gross_profit,gross_margin,operating_income,operating_margin,net_income,net_margin,eps,source_note,created_at)
VALUES
('npc-2023fy','nanya-pcb-8046','2023FY',2023,NULL,42252.578,8177.4,19.35,6329.982,14.98,5816.589,13.77,9,'official; sources=npc-src-annual-2024','2026-12-02'),
('npc-2024fy','nanya-pcb-8046','2024FY',2024,NULL,32283.331,357.698,1.11,-1266.656,-3.92,203.727,0.63,0.32,'official; sources=npc-src-annual-2024','2026-12-02'),
('npc-2025fy','nanya-pcb-8046','2025FY',2025,NULL,40172.99,3647.052,9.08,1982.415,4.93,1946.775,4.85,3.01,'official; sources=npc-src-annual-2025','2026-12-02'),
('npc-2025q4-derived','nanya-pcb-8046','2025Q4',2025,4,11164.589,1398.173,12.52,962.954,8.63,1201.859,10.76,1.86,'research_inference; sources=npc-src-annual-2025,npc-src-q3-2026','2026-12-02'),
('npc-2026q1','nanya-pcb-8046','2026Q1',2026,1,11177.241,1771.445,15.85,1352.237,12.1,1308.626,11.71,2.03,'official; sources=npc-src-q1-2026','2026-12-02'),
('npc-2026q2','nanya-pcb-8046','2026Q2',2026,2,13575.475,3359.61,24.75,2899.368,21.36,2261.784,16.66,3.5,'official; sources=npc-src-q2-2026','2026-12-02'),
('npc-2026q3','nanya-pcb-8046','2026Q3',2026,3,16378.267,4800.893,29.31,4322.646,26.39,3297.737,20.13,5.1,'official; sources=npc-src-q3-2026','2026-12-02')
ON CONFLICT(id) DO UPDATE SET company_id=excluded.company_id,period=excluded.period,fiscal_year=excluded.fiscal_year,quarter=excluded.quarter,revenue=excluded.revenue,gross_profit=excluded.gross_profit,gross_margin=excluded.gross_margin,operating_income=excluded.operating_income,operating_margin=excluded.operating_margin,net_income=excluded.net_income,net_margin=excluded.net_margin,eps=excluded.eps,source_note=excluded.source_note,created_at=excluded.created_at;

INSERT INTO research_monthly_revenue
(id,company_id,year,month,revenue,mom,yoy,created_at)
VALUES
('npc-2026-01','nanya-pcb-8046',2026,1,3720,-5.2,44.97,'2026-12-02'),
('npc-2026-02','nanya-pcb-8046',2026,2,3166,-14.89,12.83,'2026-12-02'),
('npc-2026-03','nanya-pcb-8046',2026,3,4291,35.53,39.05,'2026-12-02'),
('npc-2026-04','nanya-pcb-8046',2026,4,4451,3.73,39.49,'2026-12-02'),
('npc-2026-05','nanya-pcb-8046',2026,5,4440,-0.25,35.82,'2026-12-02'),
('npc-2026-06','nanya-pcb-8046',2026,6,4684,5.5,50.03,'2026-12-02'),
('npc-2026-07','nanya-pcb-8046',2026,7,5440,16.14,50.23,'2026-12-02'),
('npc-2026-08','nanya-pcb-8046',2026,8,5353,-1.6,40.61,'2026-12-02'),
('npc-2026-09','nanya-pcb-8046',2026,9,5586,4.35,57.84,'2026-12-02'),
('npc-2026-10','nanya-pcb-8046',2026,10,6288.839,12.585860329090682,69.67407659622229,'2026-12-02')
ON CONFLICT(id) DO UPDATE SET company_id=excluded.company_id,year=excluded.year,month=excluded.month,revenue=excluded.revenue,mom=excluded.mom,yoy=excluded.yoy,created_at=excluded.created_at;

INSERT INTO research_segments
(id,company_id,period,segment,revenue,share,is_estimate,created_at)
VALUES
('npc-2026q3-circuit-boards','nanya-pcb-8046','2026Q3','電路板',15942.371,97.34,0,'2026-12-02'),
('npc-2026q3-other','nanya-pcb-8046','2026Q3','其他',435.896,2.66,0,'2026-12-02'),
('npc-2026ytd-circuit-boards','nanya-pcb-8046','2026YTD9M','電路板',40024.948,97.31,0,'2026-12-02'),
('npc-2026ytd-other','nanya-pcb-8046','2026YTD9M','其他',1106.035,2.69,0,'2026-12-02')
ON CONFLICT(id) DO UPDATE SET company_id=excluded.company_id,period=excluded.period,segment=excluded.segment,revenue=excluded.revenue,share=excluded.share,is_estimate=excluded.is_estimate,created_at=excluded.created_at;

INSERT INTO research_forecasts
(id,company_id,fiscal_year,scenario,revenue,gross_margin,net_income,eps,opto_share,notes,created_at)
VALUES
('npc-2026-bear','nanya-pcb-8046',2026,'bear',57519.822,23.82,8845.021,13.69,NULL,'Q4營收16,388.839百萬元，毛利率23%、費用率5.50%、業外-160百萬元、稅率27%、非控制權益0百萬元。加計前三季歸母6,868.147百萬元。基礎股數646.166百萬股；EPS 13.69元。','2026-12-02'),
('npc-2026-base','nanya-pcb-8046',2026,'consensus',59619.822,24.72,9849.472,15.24,NULL,'Q4營收18,488.839百萬元，毛利率26%、費用率4.50%、業外+0百萬元、稅率25%、非控制權益0百萬元。加計前三季歸母6,868.147百萬元。基礎股數646.166百萬股；EPS 15.24元。','2026-12-02'),
('npc-2026-bull','nanya-pcb-8046',2026,'bull',61019.822,25.73,10779.815,16.68,NULL,'Q4營收19,888.839百萬元，毛利率29%、費用率3.75%、業外+125百萬元、稅率24%、非控制權益0百萬元。加計前三季歸母6,868.147百萬元。基礎股數646.166百萬股；EPS 16.68元。','2026-12-02'),
('npc-2027-bear','nanya-pcb-8046',2027,'bear',60000,22,6314.5,9.77,NULL,'全年營收60,000.000百萬元，毛利率22%、費用率7.00%、業外-350百萬元、稅率27%、非控制權益0百萬元。基礎股數646.166百萬股；EPS 9.77元。','2026-12-02'),
('npc-2027-base','nanya-pcb-8046',2027,'consensus',68562.795,26,10798.64,16.71,NULL,'全年營收68,562.795百萬元，毛利率26%、費用率5.00%、業外+0百萬元、稅率25%、非控制權益0百萬元。基礎股數646.166百萬股；EPS 16.71元。','2026-12-02'),
('npc-2027-bull','nanya-pcb-8046',2027,'bull',77505.769,28,14327.052,22.17,NULL,'全年營收77,505.769百萬元，毛利率28%、費用率4.00%、業外+250百萬元、稅率24%、非控制權益0百萬元。基礎股數646.166百萬股；EPS 22.17元。','2026-12-02')
ON CONFLICT(id) DO UPDATE SET company_id=excluded.company_id,fiscal_year=excluded.fiscal_year,scenario=excluded.scenario,revenue=excluded.revenue,gross_margin=excluded.gross_margin,net_income=excluded.net_income,eps=excluded.eps,opto_share=excluded.opto_share,notes=excluded.notes,created_at=excluded.created_at;

INSERT INTO research_capacity_events
(id,company_id,event_date,label,equipment,technology,delta_units,base_units,expected_online_date,actual_online_date,status,notes)
VALUES
('npc-cap-1p6t-switch','nanya-pcb-8046','2026-Q2','1.6T交換器應用載板量產','ABF／高階IC載板產線','1.6T switch application substrate',NULL,NULL,'2026-Q2',NULL,'公司稱已量產','公司簡報的管理層陳述；未揭露名目/有效產能、良率、出貨量、客戶或營收。量產不等於已知利用率或獲利貢獻。'),
('npc-cap-abf-roadmap','nanya-pcb-8046','2026-11-27','AI伺服器ASIC／CPU與高速交換器用高層數ABF開發','ABF載板產線與客戶共同開發','大型尺寸／高層數IC載板',NULL,NULL,'未揭露',NULL,'開發中；時程待驗證','法說PDF第7頁展望Q4量產AI ASIC等產品。第12頁另述新世代ASIC、CPU與高速交換器高層數載板開發；個別開發案認證、產能、良率與收入貢獻待揭露。')
ON CONFLICT(id) DO UPDATE SET company_id=excluded.company_id,event_date=excluded.event_date,label=excluded.label,equipment=excluded.equipment,technology=excluded.technology,delta_units=excluded.delta_units,base_units=excluded.base_units,expected_online_date=excluded.expected_online_date,actual_online_date=excluded.actual_online_date,status=excluded.status,notes=excluded.notes;

INSERT INTO research_catalysts
(id,company_id,title,impact,status,notes,updated_at)
VALUES
('npc-cat-revenue-runrate','nanya-pcb-8046','月營收延續高檔並保持年增','high','active','10月營收年增69.67%；觀察11–12月是否維持近期規模，並確認營收穿透至毛利及營業現金流。','2026-12-02'),
('npc-cat-1p6t','nanya-pcb-8046','1.6T交換器與AI伺服器高階載板放量','high','monitor','公司稱1.6T交換器載板於2026Q2量產，並開發AI伺服器ASIC/CPU與高速交換器高層ABF；等待產品別收入、毛利或可核對出貨證據。','2026-12-02'),
('npc-cat-margin','nanya-pcb-8046','毛利率改善維持並轉成現金','high','monitor','Q1至Q3毛利率逐季提升；追蹤高階組合、折舊與現金回收，不將單季高點直接年化。','2026-12-02')
ON CONFLICT(id) DO UPDATE SET company_id=excluded.company_id,title=excluded.title,impact=excluded.impact,status=excluded.status,notes=excluded.notes,updated_at=excluded.updated_at;

INSERT INTO research_risks
(id,company_id,title,impact,probability,status,notes,updated_at)
VALUES
('npc-risk-working-capital','nanya-pcb-8046','應收、存貨與合約負債使現金轉換落後','high','medium','watch','2026年前三季營運資金變動吸收74.86億元；應收及存貨較2025年底增加，合約負債下降。若出貨未轉為回款，帳面獲利可能先於現金流。','2026-12-02'),
('npc-risk-fx','nanya-pcb-8046','匯兌與政府補助造成業外及EPS波動','high','medium','watch','2024年匯兌利益5.57億元、政府補助2.87億元；2025全年匯兌損失1.58億元，而2025年前三季匯兌損失4.07億元，期間變化顯著。未有逐項稅後歸屬前不調整法定EPS。','2026-12-02'),
('npc-risk-margin','nanya-pcb-8046','高毛利產品組合、利用率與折舊未充分量化','high','medium','watch','財報未按ABF、BT及一般PCB拆分收入，簡報也未披露新產品產能/良率/稼動率；若營收回升主要來自較低毛利品項，獲利率可能回落。 2023–2025年取得設備支出約117.79、23.79、24.22億元，折舊約58.96、64.60、68.94億元。需求成長所需資本支出與既有產能餘裕待確認。','2026-12-02'),
('npc-risk-cycle','nanya-pcb-8046','伺服器與網通資本支出、認證及供需循環','medium-high','medium','monitor','公司對資料中心、伺服器和交換器需求的說明屬管理層觀點；客戶平台時程、供應商導入與終端支出變化會影響出貨延續。','2026-12-02')
ON CONFLICT(id) DO UPDATE SET company_id=excluded.company_id,title=excluded.title,impact=excluded.impact,probability=excluded.probability,status=excluded.status,notes=excluded.notes,updated_at=excluded.updated_at;

INSERT INTO research_signal_rules
(id,company_id,metric,green_condition,yellow_condition,red_condition,weight,notes)
VALUES
('npc-rule-revenue','nanya-pcb-8046','月營收年增','年增>30%且至少連續2個月','年增為正但未連續達門檻','年增轉負且連續2個月',1.4,'research_inference; sources=npc-src-company-ir,npc-src-twse-oct-2026'),
('npc-rule-gm','nanya-pcb-8046','季度毛利率','≥25%連續2季','20–25%，或僅1季≥25%','<20%連續2季',1.5,'research_inference; sources=npc-src-q1-2026,npc-src-q2-2026,npc-src-q3-2026'),
('npc-rule-cash','nanya-pcb-8046','營業現金流／歸母淨利','當年累計CFO／同期歸母淨利達100%，且營運資金變動有出貨與回款佐證','75–100%或營運資金短期吸收現金','<75%連續2期或營業現金流轉負',1.5,'research_inference; sources=npc-src-q3-2026'),
('npc-rule-eq','nanya-pcb-8046','業外與盈餘品質','近期業外占比低於門檻且EPS由營業獲利支持','任一期間觸發EQ-01 L2或常態EPS未能可靠量化','本業轉弱且獲利主要依賴不可持續業外',1.3,'research_inference; sources=npc-src-annual-2024,npc-src-annual-2025,npc-src-q1-2026,npc-src-q3-2026'),
('npc-rule-product','nanya-pcb-8046','產品組合與新平台驗證','產品mix公開揭露且連續2期收入/毛利貢獻改善','公司已述量產或開發，但收入/產能貢獻未量化','產品進度延遲或組合未反映於營業利益',1.2,'research_inference; sources=npc-src-q3-2026,npc-src-ir-presentation-2026h1')
ON CONFLICT(id) DO UPDATE SET company_id=excluded.company_id,metric=excluded.metric,green_condition=excluded.green_condition,yellow_condition=excluded.yellow_condition,red_condition=excluded.red_condition,weight=excluded.weight,notes=excluded.notes;

INSERT INTO research_signal_snapshots
(id,company_id,as_of_date,metric,status,value_text,source_type,notes)
VALUES
('npc-sig-overall','nanya-pcb-8046','2026-12-02','整體研究判讀','yellow','黃燈｜營收與營業獲利快速回升，現金轉換和產品組合仍待驗證','research_inference','基本面證據成熟度燈號，不是股價評等。'),
('npc-sig-revenue','nanya-pcb-8046','2026-12-02','營收動能','green','2026/10 62.89億元；YoY +69.67%；1–10月YoY +44.95%','official','10月用TWSE精確值；1–9月月趨勢採公司IR整百萬元公布數。'),
('npc-sig-margin','nanya-pcb-8046','2026-12-02','毛利率與營業槓桿','yellow','2026Q3 GM 29.31%；OPM 26.39%','official','Q1到Q3連續改善，但目前僅一季毛利率超過25%，尚未證明穩態。'),
('npc-sig-cash','nanya-pcb-8046','2026-12-02','現金轉換','yellow','2026年前三季CFO／歸母淨利約84%','research_inference','營運資金吸收74.86億元，主要涉及應收、存貨及合約負債變動。'),
('npc-sig-eq','nanya-pcb-8046','2026-12-02','盈餘品質／業外','yellow','2024年業外占比顯著，2025年度及個別季度持續追蹤；常態EPS尚待量化','research_inference','匯兌及補助已追至財報附註；逐項稅後EPS無法可靠量化，常態EPS列待驗證。'),
('npc-sig-capacity','nanya-pcb-8046','2026-12-02','新產品／產能兌現','yellow','公司稱1.6T交換器載板於2026Q2量產；產能與收入未揭露','official','11月27日法說展望Q4量產AI ASIC等產品，產能與個別產品收入待揭露。')
ON CONFLICT(id) DO UPDATE SET company_id=excluded.company_id,as_of_date=excluded.as_of_date,metric=excluded.metric,status=excluded.status,value_text=excluded.value_text,source_type=excluded.source_type,notes=excluded.notes;

INSERT INTO research_sources
(id,company_id,source_type,source_group,source_title,published_date,url,file_name,notes,confidence)
VALUES
('npc-src-company-profile','nanya-pcb-8046','official','南亞電路板','公司簡介與產品範圍',NULL,'https://www.nanyapcb.com.tw/nypcb/Chinese/AboutNanYaPCB/CompanyProfile/Company',NULL,'公司名稱、股數、產品範圍與據點；產品包括傳統PCB、HDI、Rigid-Flex、ABF及PP載板。; accessed=2026-11-20; periods=company profile','high'),
('npc-src-company-ir','nanya-pcb-8046','official','南亞電路板','官方月營收資料（2023–2026年10月）',NULL,'https://www.nanyapcb.com.tw/nypcb/Chinese/InvestorRelations/FinancialReports',NULL,'營收表單位為新台幣百萬元並以整數呈現；2026年1–9月月增/年增率依公布整數近似計算。; accessed=2026-11-20; periods=2023/01-2026/10','high'),
('npc-src-twse-oct-2026','nanya-pcb-8046','official','臺灣證券交易所 OpenAPI','上市公司每月營業收入彙總表（8046，2026年10月）','2026-11-17','https://openapi.twse.com.tw/v1/opendata/t187ap05_L',NULL,'10月營收6,288.839百萬元；MoM +12.59%、YoY +69.67%；1–10月累計47,419.822百萬元、YoY +44.95%。; accessed=2026-11-20; periods=2026/10','high'),
('npc-src-annual-2025','nanya-pcb-8046','official','南亞電路板','2025年度合併財務報告（114年度 IFRSs）','2026-02-24','https://www.nanyapcb.com.tw/nypcb/images/InvestorRelations/FinancialReport/114Q4.pdf',NULL,'合併損益表印刷第6頁，EPS附註印刷第32–33頁，業外明細印刷第35頁。; accessed=2026-11-20; periods=2024FY|2025FY','high'),
('npc-src-annual-2024','nanya-pcb-8046','official','南亞電路板','2024年度合併財務報告（113年度 IFRSs）','2025-02-27','https://www.nanyapcb.com.tw/nypcb/images/InvestorRelations/FinancialReport/113Q4.pdf',NULL,'損益表印刷頁6、EPS附註六(十二)、業外附註六(十五)；單位新台幣千元。; accessed=2026-11-20; periods=2023FY|2024FY','high'),
('npc-src-q1-2026','nanya-pcb-8046','official','南亞電路板','2026年第一季合併財務報告（115Q1 IFRSs）',NULL,'https://www.nanyapcb.com.tw/nypcb/images/InvestorRelations/FinancialReport/115Q1.pdf',NULL,'損益表印刷頁4、EPS附註六(十二)、匯兌損益與貨幣性項目附註六(十六)。; accessed=2026-11-20; periods=2026Q1','high'),
('npc-src-q2-2026','nanya-pcb-8046','official','南亞電路板','2026年第二季合併財務報告（115Q2 IFRSs）',NULL,'https://www.nanyapcb.com.tw/nypcb/images/InvestorRelations/FinancialReport/115Q2.pdf',NULL,'損益表印刷頁4、EPS附註六(十二)、業外明細附註六(十五)。; accessed=2026-11-20; periods=2026Q2|2026H1','high'),
('npc-src-q3-2026','nanya-pcb-8046','official','南亞電路板','2026年第三季合併財務報告（115Q3 IFRSs）','2026-11-05','https://www.nanyapcb.com.tw/nypcb/images/InvestorRelations/FinancialReport/115Q3.pdf',NULL,'損益表頁4、EPS與產品/地區揭露頁19–20、現金流量表頁6–7、業外明細頁22；並提供2025前三季比較數。; accessed=2026-11-20; periods=2025Q3|2025YTD9M|2026Q3|2026YTD9M','high'),
('npc-src-ir-presentation-2026h1','nanya-pcb-8046','official','南亞電路板','2026年營運說明與產品發展方向','2026-08-27','https://www.nanyapcb.com.tw/nypcb/images/InvestorRelations/FinancialReport/NYPCBCH20260506.pdf',NULL,'公司稱1.6T交換器應用載板於2026Q2量產，並介紹高階ABF開發；未揭露產能、良率、客戶或相關收入。 依官方投資人關係頁連結與PDF封面確認出刊日期為2026年8月27日，檔名沿用網站原路徑。; accessed=2026-11-20; periods=2026H1','high'),
('twse-close-8046','nanya-pcb-8046','official','臺灣證券交易所','12月1日個股日成交資訊',NULL,'https://www.twse.com.tw/rwd/zh/afterTrading/STOCK_DAY?date=20261201&stockNo=8046&response=json',NULL,'收盤價792.0元。; accessed=2026-12-02; periods=2026-12-01','high'),
('npc-nov-forum','nanya-pcb-8046','official','南亞電路板','2026年11月27日第三季營運概況',NULL,'https://www.nanyapcb.com.tw/nypcb/images/InvestorRelations/FinancialReport/NYPCBCH20261126.pdf',NULL,'簡報印刷頁7–8揭露應用別占比，PDF第7及12頁說明1.6T量產及高層數載板開發。; accessed=2026-12-02; periods=2026Q3','high')
ON CONFLICT(id) DO UPDATE SET company_id=excluded.company_id,source_type=excluded.source_type,source_group=excluded.source_group,source_title=excluded.source_title,published_date=excluded.published_date,url=excluded.url,file_name=excluded.file_name,notes=excluded.notes,confidence=excluded.confidence;

INSERT INTO research_reports
(id,company_id,title,slug,summary,thesis,status,version,html_path,pdf_path,created_at,updated_at,published_at)
VALUES
('nanya-pcb-8046-full-v1','nanya-pcb-8046','南亞電路板 8046｜PCB與高階IC載板研究','nanya-pcb-8046','2026Q3營收163.78億元、EPS 5.10元；10月營收62.89億元、年增69.67%。基本面快速回升，整體維持黃燈，待現金轉換、業外品質與產品貢獻持續驗證。 估值更新至12月1日收盤。','高階伺服器／交換器需求 → ABF與PCB產品開發及量產 → 有效產能與產品組合 → 毛利率及營業利益 → 歸母EPS與營業現金流。','published','1.1','/research/reports/nanya-pcb-8046.html',NULL,'2026-12-02','2026-12-02','2026-12-02')
ON CONFLICT(id) DO UPDATE SET company_id=excluded.company_id,title=excluded.title,slug=excluded.slug,summary=excluded.summary,thesis=excluded.thesis,status=excluded.status,version=excluded.version,html_path=excluded.html_path,pdf_path=excluded.pdf_path,created_at=excluded.created_at,updated_at=excluded.updated_at,published_at=excluded.published_at;

INSERT INTO research_report_sections
(id,report_id,section_key,title,sort_order,content_json)
VALUES
('npc-sec-1','nanya-pcb-8046-full-v1','npc-sec-1','投資摘要與研究框架',1,'{"type":"summary","payloadRefs":["signalSnapshots","forecasts"],"showSources":true}'),
('npc-sec-2','nanya-pcb-8046-full-v1','npc-sec-2','已實現財務表現',2,'{"type":"financial-table","payloadRefs":["actuals"],"showSources":true}'),
('npc-sec-3','nanya-pcb-8046-full-v1','npc-sec-3','月營收動能',3,'{"type":"bar-chart","payloadRefs":["monthlyRevenue"],"showSources":true}'),
('npc-sec-4','nanya-pcb-8046-full-v1','npc-sec-4','產品組合與分部結構',4,'{"type":"financial-table","payloadRefs":["segments"],"showSources":true}'),
('npc-sec-5','nanya-pcb-8046-full-v1','npc-sec-5','獲利結構與營運槓桿',5,'{"type":"financial-table","payloadRefs":["actuals"],"showSources":true}'),
('npc-sec-6','nanya-pcb-8046-full-v1','npc-sec-6','2026F獲利與情境區間',6,'{"type":"scenario-table","payloadRefs":["forecasts"],"showSources":true}'),
('npc-sec-7','nanya-pcb-8046-full-v1','npc-sec-7','2027F成長與獲利兌現',7,'{"type":"scenario-table","payloadRefs":["forecasts"],"showSources":true}'),
('npc-sec-8','nanya-pcb-8046-full-v1','npc-sec-8','情境、敏感度與判讀邏輯',8,'{"type":"scenario-table","payloadRefs":["forecasts"],"showSources":true}'),
('npc-sec-9','nanya-pcb-8046-full-v1','npc-sec-9','產能、能力與成長兌現',9,'{"type":"capacity","payloadRefs":["capacity"],"showSources":true}'),
('npc-sec-10','nanya-pcb-8046-full-v1','npc-sec-10','驗證訊號與目前狀態',10,'{"type":"signals","payloadRefs":["signalSnapshots"],"showSources":true}'),
('npc-sec-11','nanya-pcb-8046-full-v1','npc-sec-11','升降級規則與觸發條件',11,'{"type":"financial-table","payloadRefs":["signalRules"],"showSources":true}'),
('npc-sec-12','nanya-pcb-8046-full-v1','npc-sec-12','催化劑與風險矩陣',12,'{"type":"catalysts-risks","payloadRefs":["catalysts","risks"],"showSources":true}'),
('npc-sec-13','nanya-pcb-8046-full-v1','npc-sec-13','研究結論與下階段驗證',13,'{"type":"conclusion","payloadRefs":["thesis"],"showSources":false}'),
('npc-sec-14','nanya-pcb-8046-full-v1','npc-sec-14','資料來源與研究界線',14,'{"type":"sources","payloadRefs":["sources"],"showSources":false}'),
('nanya-pcb-8046-full-v1-dashboard','nanya-pcb-8046-full-v1','dashboard-config','Dashboard Config',0,'{"currentView":"截至12月2日，最新財報為2026Q3，最新月營收為10月。Q3營收163.78億元、毛利率29.31%、營業利益43.23億元、EPS 5.10元；10月營收62.89億元、YoY +69.67%。整體黃燈：營業獲利改善已反映基本面回升，但前三季CFO約為歸母淨利84%，營運資金吸收74.86億元，產品別獲利貢獻及常態EPS仍待驗證。 10月月增12.59%採證交所9月精確基期5,585.816百萬元；月表前九月取整，與官方累計差0.017百萬元。","currentThesis":"伺服器與交換器需求回升正在轉化為營收與營業槓桿；待驗證的是高階載板有效產出與組合能否持續，以及營業獲利能否轉成現金，而非依賴匯兌或單季高點。","verificationChain":["11–12月營收能否維持高檔與強年增","Q4毛利率及營業利益能否延續Q1–Q3改善","應收帳款、存貨與合約負債能否轉成回款","追蹤法說應用組合與ABF、BT產品線揭露","公司所述1.6T量產及高層數ABF開發何時形成可核實出貨","營業現金流是否追上淨利，匯兌與業外占比是否回歸常態"],"conclusion":"11月27日法說揭露前三季網通占50%、AI與高效運算占18%。前三季營業現金流57.57億元，減設備支出9.67億元後約47.9億元。營運資金吸收74.86億元，同時包含應收、存貨變動及前期預收款轉收入；後續分別追蹤回款、庫存與設備支出。","forecastScenario":"consensus","headlineForecastYears":[2026,2027],"focusMetric":{"field":"eps","label":"EPS（元）"},"monthlyRevenue":{"focusYear":2026,"cumulativeThroughMonth":10,"unitDivisor":100,"unitLabel":"億元"},"cagrCards":[{"field":"revenue","label":"2025實績至2027自建基準營收 CAGR（30.64%）","baseYear":2025,"targetYear":2027,"baseValue":40172.99,"years":2}],"estimateNote":"2026預估接續前三季實績，以十月營收及十一、十二月假設推算Q4。各情境由毛利扣費用、計入業外及所得稅後推估歸母，股數646.166百萬股。2027採全年損益模型。輸出價格為敏感度試算。 狼友小站券商觀點按出刊日與後續財報對照，原文限內部閱覽。","brokerReview":[{"period":"2026 Q1","reports":["01/16 富邦從 ASIC 與交換器需求觀察載板稼動率，復甦的第一個檢驗點是既有產線能否多出貨。","02/24 凱基把漲價、擴產與折舊納入討論；即使需求成長，設備成本仍影響獲利兌現速度。"],"assessment":"Q1 毛利率 15.85%、營益率 12.10%，高於 2025Q4 的 12.52%、8.63%，EPS 由 1.86 元升至 2.03 元。改善已進入營業利益；財報未拆出漲價貢獻。依據：南電 2025 年及 2026Q1 合併財報。"},{"period":"2026 Q2","reports":["05/11 富邦將 ASIC、交換器需求與稼動率、良率連在一起，用以判斷漲價能否帶動毛利。","06/29 玉山也關注交換器、報價與良率，並把供應吃緊和擴產列入後續觀察。"],"assessment":"Q2 毛利率 24.75%，較 Q1 增加 8.90 個百分點；營益率 21.36%、EPS 3.50 元。營收放大後確有營業槓桿，但公開數字無法將其分別歸因於特定交換器規格或客戶。依據：南電 2026Q2 季報。"},{"period":"2026 Q3","reports":["08/07 國泰證期聚焦 ASIC 所需的 ABF 載板；09/18 國泰進一步討論交換器、ABF、BT 與擴產。"],"assessment":"Q3 營收 163.78 億元，毛利率升至 29.31%，EPS 5.10 元。財報揭露電路板收入 159.42 億元，未分列 ASIC、ABF 或交換器收入；獲利復甦有實績，應用別貢獻仍待揭露。依據：南電 2026Q3 季報。"},{"period":"2026 Q4","reports":["10/02 國泰繼續追蹤 ASIC 與 ABF、BT 報價。","10/05 元大將漲價、稼動率及 1.6T 交換器一併考量。下一步須觀察出貨能否轉為現金。"],"assessment":"10月營收62.89億元。11月27日公司法說披露前三季網通及AI/HPC占比分別為50%、18%。本頁券商資料最晚10月5日；11月27日為公司簡報。"}]}')
ON CONFLICT(id) DO UPDATE SET report_id=excluded.report_id,section_key=excluded.section_key,title=excluded.title,sort_order=excluded.sort_order,content_json=excluded.content_json;

INSERT INTO research_earnings_quality
(id,report_id,company_id,as_of_date,review_status,l2_status,payload_json,payload_hash,updated_at)
VALUES
('nanya-pcb-8046-full-v1-eq01','nanya-pcb-8046-full-v1','nanya-pcb-8046','2026-12-02','WARN','PASS','{"standard":"EQ-01-v1","reviewStatus":"WARN","reviewer":"研究資料與官方財報初核（非會計師審計）","reviewedAt":"2026-12-02","coverageNote":"完成2023–2025年度與最近四季（2025Q4推導、2026Q1–Q3）的L1；對達門檻期間以公開合併財報附註完成可取得範圍的L2追查。2025Q4為FY減9M推導，並非公司單獨公告。逐項稅後歸屬無法完整核對，因此常態EPS均標待驗證。","periods":[{"id":"npc-eq-2023fy","period":"2023FY","periodType":"annual","currency":"TWD","scale":"million","revenue":42252.578,"operatingIncome":6329.982,"nonOperatingNet":776.676,"pretaxIncome":7106.658,"incomeTax":1290.069,"netIncomeAttributable":5816.589,"reportedEps":9,"normalizedEps":null,"weightedAverageShares":646.166,"shareholdersEquity":47907.916,"adjustments":[{"id":"npc-eq-2023-fx","category":"fx","realization":"mixed","pretaxAmount":140.301,"epsImpact":null,"equityImpact":null,"method":"財報附註列匯兌利益；未拆分已實現及未實現。","sourceIds":["npc-src-annual-2024"],"claimIds":["npc-claim-earnings-quality"],"notes":"不以稅前金額直接換算EPS。"},{"id":"npc-eq-2023-subsidy","category":"other","realization":"not_applicable","pretaxAmount":82.447,"epsImpact":null,"equityImpact":null,"method":"財報附註列政府補助收入。","sourceIds":["npc-src-annual-2024"],"claimIds":["npc-claim-earnings-quality"],"notes":"持續性與現金收取時點需逐年核對。"}],"sourceIds":["npc-src-annual-2024"],"claimIds":["npc-claim-earnings-quality"],"normalizationNote":"保留法定EPS。匯兌、補助或其他業外項目的逐項稅後歸屬/非控制權益影響未能由公開附註分離，故不推算常態EPS，也不以零替代。"},{"id":"npc-eq-2024fy","period":"2024FY","periodType":"annual","currency":"TWD","scale":"million","revenue":32283.331,"operatingIncome":-1266.656,"nonOperatingNet":1429.722,"pretaxIncome":163.066,"incomeTax":-40.661,"netIncomeAttributable":203.727,"reportedEps":0.32,"normalizedEps":null,"weightedAverageShares":646.166,"shareholdersEquity":45450.38,"adjustments":[{"id":"npc-eq-2024-fx","category":"fx","realization":"mixed","pretaxAmount":557.097,"epsImpact":null,"equityImpact":null,"method":"附註六(十五)列外幣兌換利益；未提供可直接轉為歸母稅後EPS的拆分。","sourceIds":["npc-src-annual-2024"],"claimIds":["npc-claim-earnings-quality"],"notes":"占稅前淨利重大，已實現/未實現及稅後歸屬不可一概而論。"},{"id":"npc-eq-2024-subsidy","category":"other","realization":"not_applicable","pretaxAmount":286.632,"epsImpact":null,"equityImpact":null,"method":"附註六(十五)列政府補助收入。","sourceIds":["npc-src-annual-2024"],"claimIds":["npc-claim-earnings-quality"],"notes":"不將稅前補助金額直接換算EPS。"}],"sourceIds":["npc-src-annual-2024"],"claimIds":["npc-claim-earnings-quality"],"normalizationNote":"保留法定EPS。匯兌、補助或其他業外項目的逐項稅後歸屬/非控制權益影響未能由公開附註分離，故不推算常態EPS，也不以零替代。"},{"id":"npc-eq-2025fy","period":"2025FY","periodType":"annual","currency":"TWD","scale":"million","revenue":40172.99,"operatingIncome":1982.415,"nonOperatingNet":363.099,"pretaxIncome":2345.514,"incomeTax":398.739,"netIncomeAttributable":1946.775,"reportedEps":3.01,"normalizedEps":null,"weightedAverageShares":646.166,"shareholdersEquity":46122.894,"adjustments":[{"id":"npc-eq-2025-fx","category":"fx","realization":"mixed","pretaxAmount":-158.026,"epsImpact":null,"equityImpact":null,"method":"附註六(十五)列外幣兌換損失；無逐項稅後歸屬調節。","sourceIds":["npc-src-annual-2025"],"claimIds":["npc-claim-earnings-quality"],"notes":"全年匯兌方向不代表每季一致。"},{"id":"npc-eq-2025-subsidy","category":"other","realization":"not_applicable","pretaxAmount":63.717,"epsImpact":null,"equityImpact":null,"method":"附註六(十五)列政府補助收入。","sourceIds":["npc-src-annual-2025"],"claimIds":["npc-claim-earnings-quality"],"notes":"未視為固定收入或直接轉成EPS調整。"}],"sourceIds":["npc-src-annual-2025"],"claimIds":["npc-claim-earnings-quality"],"normalizationNote":"保留法定EPS。匯兌、補助或其他業外項目的逐項稅後歸屬/非控制權益影響未能由公開附註分離，故不推算常態EPS，也不以零替代。"},{"id":"npc-eq-2025q4","period":"2025Q4","periodType":"quarter","currency":"TWD","scale":"million","revenue":11164.589,"operatingIncome":962.954,"nonOperatingNet":445.927,"pretaxIncome":1408.881,"incomeTax":207.022,"netIncomeAttributable":1201.859,"reportedEps":1.86,"normalizedEps":null,"weightedAverageShares":646.166,"shareholdersEquity":46122.894,"adjustments":[{"id":"npc-eq-2025q4-fx","category":"fx","realization":"mixed","pretaxAmount":248.894,"epsImpact":null,"equityImpact":null,"method":"FY2025匯兌損失-158.026減2025年前三季匯兌損失-406.920，推導Q4匯兌利益約248.894百萬元。","sourceIds":["npc-src-annual-2025","npc-src-q3-2026"],"claimIds":["npc-claim-earnings-quality"],"notes":"Q4為FY減9M推導；含已實現與未實現，無單項稅後EPS拆分。"}],"sourceIds":["npc-src-annual-2025","npc-src-q3-2026"],"claimIds":["npc-claim-earnings-quality"],"normalizationNote":"保留法定EPS。匯兌、補助或其他業外項目的逐項稅後歸屬/非控制權益影響未能由公開附註分離，故不推算常態EPS，也不以零替代。"},{"id":"npc-eq-2026q1","period":"2026Q1","periodType":"quarter","currency":"TWD","scale":"million","revenue":11177.241,"operatingIncome":1352.237,"nonOperatingNet":245.96,"pretaxIncome":1598.197,"incomeTax":289.571,"netIncomeAttributable":1308.626,"reportedEps":2.03,"normalizedEps":null,"weightedAverageShares":646.166,"shareholdersEquity":46706.57,"adjustments":[{"id":"npc-eq-2026q1-fx","category":"fx","realization":"mixed","pretaxAmount":111.877,"epsImpact":null,"equityImpact":null,"method":"附註六(十六)列貨幣性項目匯兌利益（含已實現及未實現）111.877百萬元；損益表其他利益及損失111.910百萬元。","sourceIds":["npc-src-q1-2026"],"claimIds":["npc-claim-earnings-quality"],"notes":"兩數接近但不能假設完全相同，未逐項估算稅後EPS。"}],"sourceIds":["npc-src-q1-2026"],"claimIds":["npc-claim-earnings-quality"],"normalizationNote":"保留法定EPS。匯兌、補助或其他業外項目的逐項稅後歸屬/非控制權益影響未能由公開附註分離，故不推算常態EPS，也不以零替代。"},{"id":"npc-eq-2026q2","period":"2026Q2","periodType":"quarter","currency":"TWD","scale":"million","revenue":13575.475,"operatingIncome":2899.368,"nonOperatingNet":76.264,"pretaxIncome":2975.632,"incomeTax":713.848,"netIncomeAttributable":2261.784,"reportedEps":3.5,"normalizedEps":null,"weightedAverageShares":646.166,"shareholdersEquity":49260.894,"adjustments":[{"id":"npc-eq-2026q2-fx","category":"fx","realization":"mixed","pretaxAmount":-37.781,"epsImpact":null,"equityImpact":null,"method":"附註六(十五)列Q2外幣兌換損失37.781百萬元。","sourceIds":["npc-src-q2-2026"],"claimIds":["npc-claim-earnings-quality"],"notes":"相對稅前淨利有限，不進行常態EPS調整。"}],"sourceIds":["npc-src-q2-2026"],"claimIds":["npc-claim-earnings-quality"],"normalizationNote":"保留法定EPS。匯兌、補助或其他業外項目的逐項稅後歸屬/非控制權益影響未能由公開附註分離，故不推算常態EPS，也不以零替代。"},{"id":"npc-eq-2026q3","period":"2026Q3","periodType":"quarter","currency":"TWD","scale":"million","revenue":16378.267,"operatingIncome":4322.646,"nonOperatingNet":130.912,"pretaxIncome":4453.558,"incomeTax":1155.821,"netIncomeAttributable":3297.737,"reportedEps":5.1,"normalizedEps":null,"weightedAverageShares":646.166,"shareholdersEquity":52851.949,"adjustments":[{"id":"npc-eq-2026q3-fx","category":"fx","realization":"mixed","pretaxAmount":-28.184,"epsImpact":null,"equityImpact":null,"method":"附註六(十五)列Q3外幣兌換損失28.184百萬元。","sourceIds":["npc-src-q3-2026"],"claimIds":["npc-claim-earnings-quality"],"notes":"業外淨額同時含利息、其他收入及權益法損益，不直接換算EPS調整。"}],"sourceIds":["npc-src-q3-2026"],"claimIds":["npc-claim-earnings-quality"],"normalizationNote":"保留法定EPS。匯兌、補助或其他業外項目的逐項稅後歸屬/非控制權益影響未能由公開附註分離，故不推算常態EPS，也不以零替代。"}],"qualitativeFlags":["other"],"l2":{"status":"PASS","summary":"已核對2023–2025業外損益明細、2025Q4匯兌變動推導，以及2026Q1–Q3匯兌/其他收入附註；辨別損益匯兌與不列入EPS的OCI換算差額，並記錄政府補助。公司揭露匯兌含已實現及未實現，但未逐項揭露相關稅額/歸母稅後EPS影響，故不提供常態EPS；本項追查完成但報告保留WARN。","sourceIds":["npc-src-annual-2024","npc-src-annual-2025","npc-src-q1-2026","npc-src-q2-2026","npc-src-q3-2026"],"claimIds":["npc-claim-earnings-quality"]},"valuation":{"epsBasis":"forecast","prospectiveModelOnly":true,"doubleCountChecked":true,"notes":"12/01 收盤 792 元；除以 2027 自建基準 EPS 16.71 元，隱含 47.4 倍。表中倍數為研究壓力測試假設，價格由各情境 EPS 乘以指定倍數。 資料欄位 consensus 對應本站自建基準。","scenarios":[{"id":"pe-bear-20","epsBasis":"forecast","period":"2027F","scenario":"bear","eps":9.77,"multiple":20,"impliedPrice":195.4,"sourceIds":["twse-close-8046","npc-src-q3-2026","npc-src-company-ir","npc-src-company-profile","npc-src-ir-presentation-2026h1","npc-nov-forum"]},{"id":"pe-bear-30","epsBasis":"forecast","period":"2027F","scenario":"bear","eps":9.77,"multiple":30,"impliedPrice":293.1,"sourceIds":["twse-close-8046","npc-src-q3-2026","npc-src-company-ir","npc-src-company-profile","npc-src-ir-presentation-2026h1","npc-nov-forum"]},{"id":"pe-bear-40","epsBasis":"forecast","period":"2027F","scenario":"bear","eps":9.77,"multiple":40,"impliedPrice":390.8,"sourceIds":["twse-close-8046","npc-src-q3-2026","npc-src-company-ir","npc-src-company-profile","npc-src-ir-presentation-2026h1","npc-nov-forum"]},{"id":"pe-bear-50","epsBasis":"forecast","period":"2027F","scenario":"bear","eps":9.77,"multiple":50,"impliedPrice":488.5,"sourceIds":["twse-close-8046","npc-src-q3-2026","npc-src-company-ir","npc-src-company-profile","npc-src-ir-presentation-2026h1","npc-nov-forum"]},{"id":"pe-house-base-20","epsBasis":"forecast","period":"2027F","scenario":"consensus","eps":16.71,"multiple":20,"impliedPrice":334.2,"sourceIds":["twse-close-8046","npc-src-q3-2026","npc-src-company-ir","npc-src-company-profile","npc-src-ir-presentation-2026h1","npc-nov-forum"]},{"id":"pe-house-base-30","epsBasis":"forecast","period":"2027F","scenario":"consensus","eps":16.71,"multiple":30,"impliedPrice":501.3,"sourceIds":["twse-close-8046","npc-src-q3-2026","npc-src-company-ir","npc-src-company-profile","npc-src-ir-presentation-2026h1","npc-nov-forum"]},{"id":"pe-house-base-40","epsBasis":"forecast","period":"2027F","scenario":"consensus","eps":16.71,"multiple":40,"impliedPrice":668.4,"sourceIds":["twse-close-8046","npc-src-q3-2026","npc-src-company-ir","npc-src-company-profile","npc-src-ir-presentation-2026h1","npc-nov-forum"]},{"id":"pe-house-base-50","epsBasis":"forecast","period":"2027F","scenario":"consensus","eps":16.71,"multiple":50,"impliedPrice":835.5,"sourceIds":["twse-close-8046","npc-src-q3-2026","npc-src-company-ir","npc-src-company-profile","npc-src-ir-presentation-2026h1","npc-nov-forum"]},{"id":"pe-bull-20","epsBasis":"forecast","period":"2027F","scenario":"bull","eps":22.17,"multiple":20,"impliedPrice":443.4,"sourceIds":["twse-close-8046","npc-src-q3-2026","npc-src-company-ir","npc-src-company-profile","npc-src-ir-presentation-2026h1","npc-nov-forum"]},{"id":"pe-bull-30","epsBasis":"forecast","period":"2027F","scenario":"bull","eps":22.17,"multiple":30,"impliedPrice":665.1,"sourceIds":["twse-close-8046","npc-src-q3-2026","npc-src-company-ir","npc-src-company-profile","npc-src-ir-presentation-2026h1","npc-nov-forum"]},{"id":"pe-bull-40","epsBasis":"forecast","period":"2027F","scenario":"bull","eps":22.17,"multiple":40,"impliedPrice":886.8,"sourceIds":["twse-close-8046","npc-src-q3-2026","npc-src-company-ir","npc-src-company-profile","npc-src-ir-presentation-2026h1","npc-nov-forum"]},{"id":"pe-bull-50","epsBasis":"forecast","period":"2027F","scenario":"bull","eps":22.17,"multiple":50,"impliedPrice":1108.5,"sourceIds":["twse-close-8046","npc-src-q3-2026","npc-src-company-ir","npc-src-company-profile","npc-src-ir-presentation-2026h1","npc-nov-forum"]}]},"notes":"L2 PASS表示已完成公開資料可得範圍追查，不代表常態EPS已精確計算或未來匯兌不再波動。 年報現金流量表另列未實現匯兌調整，與業外附註的全部匯兌口徑不同。2025年度其他收入的其他項為273.853百萬元，項目性質待細分。"}','9d5941f833b9f069166f4e88baaaabd581391049e282fcd4900cf2ebd32c4f17','2026-12-02')
ON CONFLICT(id) DO UPDATE SET report_id=excluded.report_id,company_id=excluded.company_id,as_of_date=excluded.as_of_date,review_status=excluded.review_status,l2_status=excluded.l2_status,payload_json=excluded.payload_json,payload_hash=excluded.payload_hash,updated_at=excluded.updated_at;


-- Remove stale rows only after all canonical rows have been upserted.

DELETE FROM research_financial_actuals WHERE company_id='nanya-pcb-8046' AND id NOT IN ('npc-2023fy','npc-2024fy','npc-2025fy','npc-2025q4-derived','npc-2026q1','npc-2026q2','npc-2026q3');

DELETE FROM research_monthly_revenue WHERE company_id='nanya-pcb-8046' AND id NOT IN ('npc-2026-01','npc-2026-02','npc-2026-03','npc-2026-04','npc-2026-05','npc-2026-06','npc-2026-07','npc-2026-08','npc-2026-09','npc-2026-10');

DELETE FROM research_segments WHERE company_id='nanya-pcb-8046' AND id NOT IN ('npc-2026q3-circuit-boards','npc-2026q3-other','npc-2026ytd-circuit-boards','npc-2026ytd-other');

DELETE FROM research_forecasts WHERE company_id='nanya-pcb-8046' AND id NOT IN ('npc-2026-bear','npc-2026-base','npc-2026-bull','npc-2027-bear','npc-2027-base','npc-2027-bull');

DELETE FROM research_capacity_events WHERE company_id='nanya-pcb-8046' AND id NOT IN ('npc-cap-1p6t-switch','npc-cap-abf-roadmap');

DELETE FROM research_catalysts WHERE company_id='nanya-pcb-8046' AND id NOT IN ('npc-cat-revenue-runrate','npc-cat-1p6t','npc-cat-margin');

DELETE FROM research_risks WHERE company_id='nanya-pcb-8046' AND id NOT IN ('npc-risk-working-capital','npc-risk-fx','npc-risk-margin','npc-risk-cycle');

DELETE FROM research_signal_rules WHERE company_id='nanya-pcb-8046' AND id NOT IN ('npc-rule-revenue','npc-rule-gm','npc-rule-cash','npc-rule-eq','npc-rule-product');

DELETE FROM research_signal_snapshots WHERE company_id='nanya-pcb-8046' AND id NOT IN ('npc-sig-overall','npc-sig-revenue','npc-sig-margin','npc-sig-cash','npc-sig-eq','npc-sig-capacity');

DELETE FROM research_sources WHERE company_id='nanya-pcb-8046' AND id NOT IN ('npc-src-company-profile','npc-src-company-ir','npc-src-twse-oct-2026','npc-src-annual-2025','npc-src-annual-2024','npc-src-q1-2026','npc-src-q2-2026','npc-src-q3-2026','npc-src-ir-presentation-2026h1','twse-close-8046','npc-nov-forum');

DELETE FROM research_reports WHERE company_id='nanya-pcb-8046' AND id NOT IN ('nanya-pcb-8046-full-v1');

DELETE FROM research_report_sections WHERE report_id='nanya-pcb-8046-full-v1' AND id NOT IN ('npc-sec-1','npc-sec-2','npc-sec-3','npc-sec-4','npc-sec-5','npc-sec-6','npc-sec-7','npc-sec-8','npc-sec-9','npc-sec-10','npc-sec-11','npc-sec-12','npc-sec-13','npc-sec-14','nanya-pcb-8046-full-v1-dashboard');
