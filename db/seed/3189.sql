PRAGMA foreign_keys = ON;

INSERT INTO research_companies
(id,ticker,market,name,slug,sector,industry,currency,description,status,created_at,updated_at)
VALUES
('kinsus-3189','3189','TW','景碩科技','kinsus-3189','電子零組件','IC載板及光學','TWD','載板與光學為兩個營運部門。先進封裝載板承接晶片與系統板之間的訊號及電源傳輸。','active','2026-12-02','2026-12-02')
ON CONFLICT(id) DO UPDATE SET ticker=excluded.ticker,market=excluded.market,name=excluded.name,slug=excluded.slug,sector=excluded.sector,industry=excluded.industry,currency=excluded.currency,description=excluded.description,status=excluded.status,created_at=excluded.created_at,updated_at=excluded.updated_at;

INSERT INTO research_financial_actuals
(id,company_id,period,fiscal_year,quarter,revenue,gross_profit,gross_margin,operating_income,operating_margin,net_income,net_margin,eps,source_note,created_at)
VALUES
('ks-2023fy','kinsus-3189','2023FY',2023,NULL,26832.187,6757.506,25.18,1042.247,3.88,47.516,0.18,0.11,'official; sources=113Q4','2026-12-02'),
('ks-2024fy','kinsus-3189','2024FY',2024,NULL,30534.979,8667.725,28.39,1095.419,3.59,48.889,0.16,0.11,'official; sources=114Q4','2026-12-02'),
('ks-2025fy','kinsus-3189','2025FY',2025,NULL,39351.096,8314.409,21.13,2669.813,6.78,1595.936,4.06,3.51,'official; sources=114Q4','2026-12-02'),
('ks-2025q4','kinsus-3189','2025Q4',2025,4,10811.438,2393.395,22.14,920.733,8.52,642.333,5.94,1.41,'research_inference; sources=114Q4,115Q3','2026-12-02'),
('ks-2026q1','kinsus-3189','2026Q1',2026,1,11104.965,2349.499,21.16,890.638,8.02,549.232,4.95,1.17,'official; sources=115Q1','2026-12-02'),
('ks-2026q2','kinsus-3189','2026Q2',2026,2,12496.254,3260.82,26.09,1678.639,13.43,1310.553,10.49,2.57,'official; sources=115Q2','2026-12-02'),
('ks-2026q3','kinsus-3189','2026Q3',2026,3,14539.741,4935.236,33.94,3215.939,22.12,2387.993,16.42,4.6,'official; sources=115Q3','2026-12-02')
ON CONFLICT(id) DO UPDATE SET company_id=excluded.company_id,period=excluded.period,fiscal_year=excluded.fiscal_year,quarter=excluded.quarter,revenue=excluded.revenue,gross_profit=excluded.gross_profit,gross_margin=excluded.gross_margin,operating_income=excluded.operating_income,operating_margin=excluded.operating_margin,net_income=excluded.net_income,net_margin=excluded.net_margin,eps=excluded.eps,source_note=excluded.source_note,created_at=excluded.created_at;

INSERT INTO research_monthly_revenue
(id,company_id,year,month,revenue,mom,yoy,created_at)
VALUES
('ks-mo-1','kinsus-3189',2026,1,3961.154,7.38,54.94,'2026-12-02'),
('ks-mo-2','kinsus-3189',2026,2,3204.487,-19.1,10,'2026-12-02'),
('ks-mo-3','kinsus-3189',2026,3,3939.324,22.93,25.06,'2026-12-02'),
('ks-mo-4','kinsus-3189',2026,4,4072.319,3.38,26.75,'2026-12-02'),
('ks-mo-5','kinsus-3189',2026,5,4199.867,3.13,33.02,'2026-12-02'),
('ks-mo-6','kinsus-3189',2026,6,4224.069,0.58,32.27,'2026-12-02'),
('ks-mo-7','kinsus-3189',2026,7,4548.833,7.69,35.85,'2026-12-02'),
('ks-mo-8','kinsus-3189',2026,8,4809.631,5.73,40.58,'2026-12-02'),
('ks-mo-9','kinsus-3189',2026,9,5181.276,7.73,44.47,'2026-12-02'),
('ks-mo-10','kinsus-3189',2026,10,5367.564,3.6,49.05,'2026-12-02')
ON CONFLICT(id) DO UPDATE SET company_id=excluded.company_id,year=excluded.year,month=excluded.month,revenue=excluded.revenue,mom=excluded.mom,yoy=excluded.yoy,created_at=excluded.created_at;

INSERT INTO research_segments
(id,company_id,period,segment,revenue,share,is_estimate,created_at)
VALUES
('ks-seg-0','kinsus-3189','2026Q3','載板',12292.803,84.55,0,'2026-12-02'),
('ks-seg-1','kinsus-3189','2026Q3','光學',2246.938,15.45,0,'2026-12-02')
ON CONFLICT(id) DO UPDATE SET company_id=excluded.company_id,period=excluded.period,segment=excluded.segment,revenue=excluded.revenue,share=excluded.share,is_estimate=excluded.is_estimate,created_at=excluded.created_at;

INSERT INTO research_forecasts
(id,company_id,fiscal_year,scenario,revenue,gross_margin,net_income,eps,opto_share,notes,created_at)
VALUES
('ks-2026-bear','kinsus-3189',2026,'bear',52808.524,27.47,5426.545,10.6,NULL,'Q4營收14,667.564百萬元，毛利率27%、費用率13.00%、業外-80百萬元、稅率20%、非控制權益400百萬元。加計前三季歸母4,247.778百萬元。基礎股數512.082百萬股；EPS 10.60元。','2026-12-02'),
('ks-2026-base','kinsus-3189',2026,'consensus',54208.524,28.94,6509.258,12.71,NULL,'Q4營收16,067.564百萬元，毛利率32%、費用率12.00%、業外+20百萬元、稅率18%、非控制權益390百萬元。加計前三季歸母4,247.778百萬元。基礎股數512.082百萬股；EPS 12.71元。','2026-12-02'),
('ks-2026-bull','kinsus-3189',2026,'bull',55308.524,29.93,7370.557,14.39,NULL,'Q4營收17,167.564百萬元，毛利率35%、費用率11.00%、業外+100百萬元、稅率17%、非控制權益380百萬元。加計前三季歸母4,247.778百萬元。基礎股數512.082百萬股；EPS 14.39元。','2026-12-02'),
('ks-2027-bear','kinsus-3189',2027,'bear',59500,26,3646.2,6.92,NULL,'全年營收59,500.000百萬元，毛利率26%、費用率14.00%、業外-350百萬元、稅率22%、非控制權益1,650百萬元。基礎股數526.900百萬股；EPS 6.92元。 設備折舊歸屬尚待揭露；費用率及毛利率為合併壓力假設。','2026-12-02'),
('ks-2027-base','kinsus-3189',2027,'consensus',69000,32,9699.5,18.41,NULL,'全年營收69,000.000百萬元，毛利率32%、費用率12.00%、業外+150百萬元、稅率19%、非控制權益1,600百萬元。基礎股數526.900百萬股；EPS 18.41元。 設備折舊歸屬尚待揭露；費用率及毛利率為合併壓力假設。','2026-12-02'),
('ks-2027-bull','kinsus-3189',2027,'bull',79500,36,15034.5,28.53,NULL,'全年營收79,500.000百萬元，毛利率36%、費用率11.00%、業外+350百萬元、稅率18%、非控制權益1,550百萬元。基礎股數526.900百萬股；EPS 28.53元。 設備折舊歸屬尚待揭露；費用率及毛利率為合併壓力假設。','2026-12-02')
ON CONFLICT(id) DO UPDATE SET company_id=excluded.company_id,fiscal_year=excluded.fiscal_year,scenario=excluded.scenario,revenue=excluded.revenue,gross_margin=excluded.gross_margin,net_income=excluded.net_income,eps=excluded.eps,opto_share=excluded.opto_share,notes=excluded.notes,created_at=excluded.created_at;

INSERT INTO research_capacity_events
(id,company_id,event_date,label,equipment,technology,delta_units,base_units,expected_online_date,actual_online_date,status,notes)
VALUES
('ks-cap-event','kinsus-3189','2026-11-18','幼獅廠擴充','先進載板生產設備','先進封裝載板',NULL,NULL,'2027H2',NULL,'多年供應與設備投資計畫','景碩公告逾10億美元現金用於購置設備。兩家公司均確認2027下半年開始供應；NVIDIA另列新增產能目標為2028年Q3到位。設備所有權、資金實收、折舊與合約會計待揭露。')
ON CONFLICT(id) DO UPDATE SET company_id=excluded.company_id,event_date=excluded.event_date,label=excluded.label,equipment=excluded.equipment,technology=excluded.technology,delta_units=excluded.delta_units,base_units=excluded.base_units,expected_online_date=excluded.expected_online_date,actual_online_date=excluded.actual_online_date,status=excluded.status,notes=excluded.notes;

INSERT INTO research_catalysts
(id,company_id,title,impact,status,notes,updated_at)
VALUES
('ks-cat','kinsus-3189','高階產品放量','high','active','若營收維持10月水準且毛利率接近第三季，基準情境的歸母淨利率較有支撐。','2026-12-02')
ON CONFLICT(id) DO UPDATE SET company_id=excluded.company_id,title=excluded.title,impact=excluded.impact,status=excluded.status,notes=excluded.notes,updated_at=excluded.updated_at;

INSERT INTO research_risks
(id,company_id,title,impact,probability,status,notes,updated_at)
VALUES
('ks-risk-cash','kinsus-3189','擴產與回款時差','high','medium','watch','設備支出先行；營收擴大時應收及存貨持續吸收現金。','2026-12-02'),
('ks-yield','kinsus-3189','驗收或良率落後','high','medium','watch','若設備由景碩認列為資產，折舊會影響投產後獲利；各方負擔及生效時間待公司揭露。','2026-12-02'),
('ks-risk-dilution','kinsus-3189','增資後每股獲利稀釋','medium','medium','watch','若1億股額度全數發行並計入全年，固定歸母獲利下EPS約下降15.95%。受讓人及發行條件待公告。','2026-12-02')
ON CONFLICT(id) DO UPDATE SET company_id=excluded.company_id,title=excluded.title,impact=excluded.impact,probability=excluded.probability,status=excluded.status,notes=excluded.notes,updated_at=excluded.updated_at;

INSERT INTO research_signal_rules
(id,company_id,metric,green_condition,yellow_condition,red_condition,weight,notes)
VALUES
('ks-rule-gm','kinsus-3189','季度毛利率','維持32%以上','26%至未滿32%','低於26%',1,'research_inference; sources=115Q3'),
('ks-rule-fcf','kinsus-3189','營業現金流減設備支出','連兩季累計轉正','負值但缺口收斂或僅一個觀察點','負值且缺口連續擴大',1,'research_inference; sources=115Q3')
ON CONFLICT(id) DO UPDATE SET company_id=excluded.company_id,metric=excluded.metric,green_condition=excluded.green_condition,yellow_condition=excluded.yellow_condition,red_condition=excluded.red_condition,weight=excluded.weight,notes=excluded.notes;

INSERT INTO research_signal_snapshots
(id,company_id,as_of_date,metric,status,value_text,source_type,notes)
VALUES
('ks-obs-gm','kinsus-3189','2026-12-02','季度毛利率','green','Q3 33.94%','research_inference','依財報公告，待下季更新。'),
('ks-obs-fcf','kinsus-3189','2026-12-02','營業現金流減設備支出','yellow','前三季負5.04億元','research_inference','現金流量表原始千元金額計算：7,446,436減7,950,788等於負504,352千元，四捨五入為負5.04億元。')
ON CONFLICT(id) DO UPDATE SET company_id=excluded.company_id,as_of_date=excluded.as_of_date,metric=excluded.metric,status=excluded.status,value_text=excluded.value_text,source_type=excluded.source_type,notes=excluded.notes;

INSERT INTO research_sources
(id,company_id,source_type,source_group,source_title,published_date,url,file_name,notes,confidence)
VALUES
('113Q4','kinsus-3189','official','景碩科技','113Q4合併財報與EPS附註','2025-02-17','https://www.kinsus.com.tw/upload/media/ir/financial-information/financial-report/113/113Q4.pdf',NULL,'日期依財務報告附註之董事會通過發布日。掃描主表經OCR並人工比對本報告引用數字。; accessed=2026-12-02; periods=2024Q4','high'),
('114Q4','kinsus-3189','official','景碩科技','114Q4合併財報與EPS附註','2026-01-30','https://www.kinsus.com.tw/upload/media/ir/financial-information/financial-report/114/114Q4.pdf',NULL,'日期依財務報告附註之董事會通過發布日。掃描主表經OCR並人工比對本報告引用數字。; accessed=2026-12-02; periods=2025Q4','high'),
('115Q1','kinsus-3189','official','景碩科技','115Q1合併財報與EPS附註','2026-05-08','https://www.kinsus.com.tw/upload/media/ir/financial-information/financial-report/115/115Q1.pdf',NULL,'日期依財務報告附註之董事會通過發布日。掃描主表經OCR並人工比對本報告引用數字。; accessed=2026-12-02; periods=2026Q1','high'),
('115Q2','kinsus-3189','official','景碩科技','115Q2合併財報與EPS附註','2026-07-31','https://www.kinsus.com.tw/upload/media/ir/financial-information/financial-report/115/115Q2.pdf',NULL,'日期依財務報告附註之董事會通過發布日。掃描主表經OCR並人工比對本報告引用數字。; accessed=2026-12-02; periods=2026Q2','high'),
('115Q3','kinsus-3189','official','景碩科技','115Q3合併財報與EPS附註','2026-10-30','https://www.kinsus.com.tw/upload/media/ir/financial-information/financial-report/115/115Q3.pdf',NULL,'日期依財務報告附註之董事會通過發布日。掃描主表經OCR並人工比對本報告引用數字。; accessed=2026-12-02; periods=2026Q3','high'),
('ks-month','kinsus-3189','official','景碩科技','合併月營收',NULL,'https://www.kinsus.com.tw/zh-tw/annual/monthly_revenue',NULL,'官方公告或財報；金額按原始單位換算。; accessed=2026-12-02; periods=2026','high'),
('ks-expansion','kinsus-3189','official','景碩科技','輝達參與幼獅廠擴產，2026年11月18日',NULL,'https://www.kinsus.com.tw/zh-tw/news/newsroom/detail/news_category1/news_20261118',NULL,'官方公告或財報；金額按原始單位換算。; accessed=2026-12-02; periods=2026','high'),
('twse-close-3189','kinsus-3189','official','臺灣證券交易所','12月1日個股日成交資訊',NULL,'https://www.twse.com.tw/rwd/zh/afterTrading/STOCK_DAY?date=20261201&stockNo=3189&response=json',NULL,'收盤價607.0元。; accessed=2026-12-02; periods=2026-12-01','high'),
('ks-nvidia','kinsus-3189','official','NVIDIA','11月17日供應鏈擴產公告',NULL,'https://blogs.nvidia.com.tw/blog/nvidia-expands-commitments-with-supply-chain-partners-to-support-ai-infrastructure-buildout/',NULL,'幼獅廠供應輝達的先進ABF產能目標高於現有3.5倍，範圍限於協議產能。; accessed=2026-12-02; periods=2026Q4','high')
ON CONFLICT(id) DO UPDATE SET company_id=excluded.company_id,source_type=excluded.source_type,source_group=excluded.source_group,source_title=excluded.source_title,published_date=excluded.published_date,url=excluded.url,file_name=excluded.file_name,notes=excluded.notes,confidence=excluded.confidence;

INSERT INTO research_reports
(id,company_id,title,slug,summary,thesis,status,version,html_path,pdf_path,created_at,updated_at,published_at)
VALUES
('kinsus-3189-v1','kinsus-3189','景碩科技 3189｜載板獲利回升與幼獅廠擴產','kinsus-3189','黃燈。Q3獲利改善主要來自載板部門。新設備的收入、折舊與現金回收取決於認證、量產及合約會計。','追蹤既有載板產線獲利、新廠認證與擴產的現金流。','published','1.1','/research/reports/kinsus-3189.html',NULL,'2026-12-02','2026-12-02','2026-12-02')
ON CONFLICT(id) DO UPDATE SET company_id=excluded.company_id,title=excluded.title,slug=excluded.slug,summary=excluded.summary,thesis=excluded.thesis,status=excluded.status,version=excluded.version,html_path=excluded.html_path,pdf_path=excluded.pdf_path,created_at=excluded.created_at,updated_at=excluded.updated_at,published_at=excluded.published_at;

INSERT INTO research_report_sections
(id,report_id,section_key,title,sort_order,content_json)
VALUES
('ks-sec-1','kinsus-3189-v1','ks-sec-1','投資摘要與研究框架',1,'{"type":"summary","payloadRefs":["signalSnapshots","forecasts"],"showSources":true}'),
('ks-sec-2','kinsus-3189-v1','ks-sec-2','已實現財務表現',2,'{"type":"financial-table","payloadRefs":["actuals"],"showSources":true}'),
('ks-sec-3','kinsus-3189-v1','ks-sec-3','月營收動能',3,'{"type":"bar-chart","payloadRefs":["monthlyRevenue"],"showSources":true}'),
('ks-sec-4','kinsus-3189-v1','ks-sec-4','產品組合與分部結構',4,'{"type":"financial-table","payloadRefs":["segments"],"showSources":true}'),
('ks-sec-5','kinsus-3189-v1','ks-sec-5','獲利結構與營運槓桿',5,'{"type":"financial-table","payloadRefs":["actuals"],"showSources":true}'),
('ks-sec-6','kinsus-3189-v1','ks-sec-6','2026F獲利與情境區間',6,'{"type":"scenario-table","payloadRefs":["forecasts"],"showSources":true}'),
('ks-sec-7','kinsus-3189-v1','ks-sec-7','2027F成長與獲利兌現',7,'{"type":"scenario-table","payloadRefs":["forecasts"],"showSources":true}'),
('ks-sec-8','kinsus-3189-v1','ks-sec-8','情境、敏感度與判讀邏輯',8,'{"type":"scenario-table","payloadRefs":["forecasts"],"showSources":true}'),
('ks-sec-9','kinsus-3189-v1','ks-sec-9','產能、能力與成長兌現',9,'{"type":"capacity","payloadRefs":["capacity"],"showSources":true}'),
('ks-sec-10','kinsus-3189-v1','ks-sec-10','驗證訊號與目前狀態',10,'{"type":"signals","payloadRefs":["signalSnapshots"],"showSources":true}'),
('ks-sec-11','kinsus-3189-v1','ks-sec-11','升降級規則與觸發條件',11,'{"type":"financial-table","payloadRefs":["signalRules"],"showSources":true}'),
('ks-sec-12','kinsus-3189-v1','ks-sec-12','催化劑與風險矩陣',12,'{"type":"catalysts-risks","payloadRefs":["catalysts","risks"],"showSources":true}'),
('ks-sec-13','kinsus-3189-v1','ks-sec-13','研究結論與下階段驗證',13,'{"type":"conclusion","payloadRefs":["thesis"],"showSources":false}'),
('ks-sec-14','kinsus-3189-v1','ks-sec-14','資料來源與研究界線',14,'{"type":"sources","payloadRefs":["sources"],"showSources":false}'),
('kinsus-3189-v1-dashboard','kinsus-3189-v1','dashboard-config','Dashboard Config',0,'{"currentView":"Q3營收145.40億元、毛利率33.94%、基本EPS 4.60元。相較Q2的26.09%毛利率，出貨增加同時拉高了每元營收的毛利。","currentThesis":"黃燈。Q3獲利改善主要來自載板部門。新設備的收入、折舊與現金回收取決於認證、量產及合約會計。","verificationChain":["11、12月營收與10月53.68億元比較","追蹤Q4載板分部營收、毛利率及現金轉換","2027下半年核對幼獅廠設備驗收、認證及出貨"],"conclusion":"前三季營業現金流74.46億元，購建設備79.51億元，以原數相減為負5.04億元。2026年3月現增7,000萬股、發行價145元；Q3期末已發行約526.900百萬股。私募1億股額度截至9月底尚未執行。","forecastScenario":"consensus","headlineForecastYears":[2026,2027],"focusMetric":{"field":"eps","label":"基本EPS（元）"},"monthlyRevenue":{"focusYear":2026,"cumulativeThroughMonth":10,"unitDivisor":100,"unitLabel":"億元"},"cagrCards":[{"field":"revenue","label":"2025實績至2027自建基準營收 CAGR（32.42%）","baseYear":2025,"targetYear":2027,"baseValue":39351.096,"years":2}],"estimateNote":"2026Q4以9月底已發行526.900百萬股作為基本股數近似；用財報9M加權507.088百萬股及273／92日估全年512.082百萬股。單季與累計基本股數採財報各自揭露，未直接加總季度EPS。2027沿用期末股本，私募另做壓力測試。 狼友小站券商觀點按出刊日與後續財報對照，原文限內部閱覽。","brokerReview":[{"period":"2026 Q1","reports":["02/01 中信把 ABF、BT 的報價調整與折舊放在一起看：售價調升後，毛利仍取決於產線負擔。","03/11 宏遠追蹤 ASIC 載板需求與產能利用率回升，供給吃緊使報價成為另一個觀察點。"],"assessment":"Q1 合併毛利率 21.16%，低於 2025Q4 的 22.14%；EPS 由 1.41 元降至 1.17 元。第一季實績尚未呈現連續改善，光靠漲價題材不足以調高獲利基準。依據：景碩 2025 年報、2026Q1 季報。"},{"period":"2026 Q2","reports":["05/12 富邦將稼動率、良率與折舊並列；同樣的訂單量，在不同良率下能交付的良品數量不同。","06/30 玉山將 ASIC 需求、報價及策略客戶參與擴產納入討論，關注範圍從既有產線延伸到下一輪供給。"],"assessment":"Q2 營收 124.96 億元，毛利率升至 26.09%，EPS 升至 2.57 元。這支持既有產線獲利改善；合併財報未量化售價、稼動率與良率各自貢獻。依據：景碩 2026Q2 季報。"},{"period":"2026 Q3","reports":["07/23 兆豐同時追蹤載板與光學，並從稼動率和漲價評估毛利率的改善空間。","09/24 富邦再檢視 ABF、BT 報價、利用率及折舊，重點在毛利改善能否延續。"],"assessment":"Q3毛利率33.94%，季增7.85個百分點；載板部門損益季增約95%，光學部門微降。部門損益按財報附註口徑，ABF與BT各自貢獻仍待揭露。依據：第二、三季合併財報。"},{"period":"2026 Q4","reports":["10/14 玉山討論策略客戶、良率及擴產，焦點轉向設備能多快轉為可出貨的產能。","11/05 富邦持續追蹤既有線的報價、稼動率及新增折舊；11/19 統一的新聞評析則聚焦輝達參與幼獅廠擴產。"],"assessment":"11/18 公司已公告輝達出資購置設備，鎖定 2027 下半年後的供應。這確認了客戶參與，量產良率與利潤仍待驗證。10 月營收 53.68 億元；截至 12/02 尚無 Q4 完整財報。依據：景碩 11/18 公告及月營收。"}]}')
ON CONFLICT(id) DO UPDATE SET report_id=excluded.report_id,section_key=excluded.section_key,title=excluded.title,sort_order=excluded.sort_order,content_json=excluded.content_json;

INSERT INTO research_earnings_quality
(id,report_id,company_id,as_of_date,review_status,l2_status,payload_json,payload_hash,updated_at)
VALUES
('kinsus-3189-v1-eq01','kinsus-3189-v1','kinsus-3189','2026-12-02','WARN','PASS','{"standard":"EQ-01-v1","reviewStatus":"WARN","reviewedAt":"2026-12-02","reviewer":"本機公開財報初核","coverageNote":"2025Q4由2025全年與前三季推導：歸母淨利1595.936−953.603＝642.333百萬元；加權股數（455.289×365−455.064×273）÷92約455.957百萬股。來源股數取至千股，單季股數為估值，EPS四捨五入為1.41元。","periods":[{"id":"ks-eq-2023fy","period":"2023FY","periodType":"annual","currency":"TWD","scale":"million","revenue":26832.187,"operatingIncome":1042.247,"pretaxIncome":1426.085,"incomeTax":255.683,"nonOperatingNet":383.838,"netIncomeAttributable":47.516,"reportedEps":0.11,"weightedAverageShares":452.221,"shareholdersEquity":null,"normalizedEps":null,"adjustments":[{"id":"ks-eq-2023fy-nonop-0","category":"fx","realization":"mixed","pretaxAmount":55.44,"epsImpact":null,"equityImpact":null,"sourceIds":["113Q4"],"claimIds":["ks-profit"],"method":"合併財報附註所列淨外幣兌換利益","notes":"財報未逐項揭露稅後歸屬，正常化EPS待核實。"},{"id":"ks-eq-2023fy-nonop-1","category":"other","realization":"not_applicable","pretaxAmount":22.976,"epsImpact":null,"equityImpact":null,"sourceIds":["113Q4"],"claimIds":["ks-profit"],"method":"合併財報附註所列政府補助利益","notes":"財報未逐項揭露稅後歸屬，正常化EPS待核實。"},{"id":"ks-eq-2023fy-nonop-2","category":"FVPL","realization":"unrealized","pretaxAmount":22.871,"epsImpact":null,"equityImpact":null,"sourceIds":["113Q4"],"claimIds":["ks-profit"],"method":"合併財報附註所列透過損益按公允價值衡量之金融資產評價利益","notes":"財報未逐項揭露稅後歸屬，正常化EPS待核實。"}],"sourceIds":["113Q4"],"claimIds":["ks-profit"],"normalizationNote":"未逐項拆出稅後及非控制權益影響，保留法定EPS。"},{"id":"ks-eq-2024fy","period":"2024FY","periodType":"annual","currency":"TWD","scale":"million","revenue":30534.979,"operatingIncome":1095.419,"pretaxIncome":1603.188,"incomeTax":272.138,"nonOperatingNet":507.769,"netIncomeAttributable":48.889,"reportedEps":0.11,"weightedAverageShares":453.754,"shareholdersEquity":null,"normalizedEps":null,"adjustments":[{"id":"ks-eq-2024fy-nonop-0","category":"fx","realization":"mixed","pretaxAmount":83.022,"epsImpact":null,"equityImpact":null,"sourceIds":["114Q4"],"claimIds":["ks-profit"],"method":"合併財報附註所列淨外幣兌換利益","notes":"財報未逐項揭露稅後歸屬，正常化EPS待核實。"},{"id":"ks-eq-2024fy-nonop-1","category":"other","realization":"not_applicable","pretaxAmount":26.568,"epsImpact":null,"equityImpact":null,"sourceIds":["114Q4"],"claimIds":["ks-profit"],"method":"合併財報附註所列政府補助利益","notes":"財報未逐項揭露稅後歸屬，正常化EPS待核實。"},{"id":"ks-eq-2024fy-nonop-2","category":"FVPL","realization":"unrealized","pretaxAmount":37.203,"epsImpact":null,"equityImpact":null,"sourceIds":["114Q4"],"claimIds":["ks-profit"],"method":"合併財報附註所列透過損益按公允價值衡量之金融資產評價利益","notes":"財報未逐項揭露稅後歸屬，正常化EPS待核實。"}],"sourceIds":["114Q4"],"claimIds":["ks-profit"],"normalizationNote":"未逐項拆出稅後及非控制權益影響，保留法定EPS。"},{"id":"ks-eq-2025fy","period":"2025FY","periodType":"annual","currency":"TWD","scale":"million","revenue":39351.096,"operatingIncome":2669.813,"pretaxIncome":3087.205,"incomeTax":369.877,"nonOperatingNet":417.392,"netIncomeAttributable":1595.936,"reportedEps":3.51,"weightedAverageShares":455.289,"shareholdersEquity":null,"normalizedEps":null,"adjustments":[{"id":"ks-eq-2025fy-nonop-0","category":"fx","realization":"mixed","pretaxAmount":38.464,"epsImpact":null,"equityImpact":null,"sourceIds":["114Q4"],"claimIds":["ks-profit"],"method":"合併財報附註所列淨外幣兌換利益","notes":"財報未逐項揭露稅後歸屬，正常化EPS待核實。"},{"id":"ks-eq-2025fy-nonop-1","category":"other","realization":"not_applicable","pretaxAmount":46.612,"epsImpact":null,"equityImpact":null,"sourceIds":["114Q4"],"claimIds":["ks-profit"],"method":"合併財報附註所列政府補助利益","notes":"財報未逐項揭露稅後歸屬，正常化EPS待核實。"},{"id":"ks-eq-2025fy-nonop-2","category":"FVPL","realization":"unrealized","pretaxAmount":17.586,"epsImpact":null,"equityImpact":null,"sourceIds":["114Q4"],"claimIds":["ks-profit"],"method":"合併財報附註所列透過損益按公允價值衡量之金融資產評價利益","notes":"財報未逐項揭露稅後歸屬，正常化EPS待核實。"}],"sourceIds":["114Q4"],"claimIds":["ks-profit"],"normalizationNote":"未逐項拆出稅後及非控制權益影響，保留法定EPS。"},{"id":"ks-eq-2025q4","period":"2025Q4","periodType":"quarter","currency":"TWD","scale":"million","revenue":10811.438,"operatingIncome":920.733,"pretaxIncome":1055.433,"incomeTax":117.505,"nonOperatingNet":134.7,"netIncomeAttributable":642.333,"reportedEps":1.41,"weightedAverageShares":455.956663,"shareholdersEquity":null,"normalizedEps":null,"adjustments":[],"sourceIds":["114Q4","115Q3"],"claimIds":["ks-profit"],"normalizationNote":"2025Q4由2025全年與前三季推導：歸母淨利1595.936−953.603＝642.333百萬元；加權股數（455.289×365−455.064×273）÷92約455.957百萬股。來源股數取至千股，單季股數為估值，EPS四捨五入為1.41元。"},{"id":"ks-eq-2026q1","period":"2026Q1","periodType":"quarter","currency":"TWD","scale":"million","revenue":11104.965,"operatingIncome":890.638,"pretaxIncome":964.461,"incomeTax":88.658,"nonOperatingNet":73.823,"netIncomeAttributable":549.232,"reportedEps":1.17,"weightedAverageShares":468.466,"shareholdersEquity":null,"normalizedEps":null,"adjustments":[],"sourceIds":["115Q1"],"claimIds":["ks-profit"],"normalizationNote":"未逐項拆出稅後及非控制權益影響，保留法定EPS。"},{"id":"ks-eq-2026q2","period":"2026Q2","periodType":"quarter","currency":"TWD","scale":"million","revenue":12496.254,"operatingIncome":1678.639,"pretaxIncome":1784.313,"incomeTax":100.87,"nonOperatingNet":105.674,"netIncomeAttributable":1310.553,"reportedEps":2.57,"weightedAverageShares":509.865,"shareholdersEquity":null,"normalizedEps":null,"adjustments":[],"sourceIds":["115Q2"],"claimIds":["ks-profit"],"normalizationNote":"未逐項拆出稅後及非控制權益影響，保留法定EPS。"},{"id":"ks-eq-2026q3","period":"2026Q3","periodType":"quarter","currency":"TWD","scale":"million","revenue":14539.741,"operatingIncome":3215.939,"pretaxIncome":3251.685,"incomeTax":490.242,"nonOperatingNet":35.746,"netIncomeAttributable":2387.993,"reportedEps":4.6,"weightedAverageShares":519.532,"shareholdersEquity":null,"normalizedEps":null,"adjustments":[],"sourceIds":["115Q3"],"claimIds":["ks-profit"],"normalizationNote":"未逐項拆出稅後及非控制權益影響，保留法定EPS。"}],"qualitativeFlags":["control_scope"],"l2":{"status":"PASS","summary":"2023、2024年業外淨額占稅前利益26.9%、31.7%；非控制權益分別分得11.23、12.82億元。Q3 2026業外僅0.36億元，合併淨利27.61億元中23.88億元歸母。利息收入與融資成本均列業外，海外換算在其他綜合損益，估值採歸母基礎。 三年比較加入外幣兌換、政府補助與金融資產評價；標示稅前金額，稅後歸母影響待揭露。","sourceIds":["113Q4","114Q4","115Q3"],"claimIds":["ks-profit"]},"notes":"個別業外項目稅額及非控制權益歸屬未單獨披露，常態EPS留空。 財報頁7的營業利益與部門附註採當期損益的合計口徑不同。","valuation":{"epsBasis":"forecast","prospectiveModelOnly":true,"doubleCountChecked":true,"notes":"12/01 收盤 607 元；除以 2027 自建基準 EPS 18.41 元，隱含 33.0 倍。表中倍數為研究壓力測試假設，價格由各情境 EPS 乘以指定倍數。 若全年加計1億股、歸母獲利持平，基準EPS降至15.47元；私募對象尚待公告。 資料欄位 consensus 對應本站自建基準。","scenarios":[{"id":"pe-bear-18","epsBasis":"forecast","period":"2027F","scenario":"bear","eps":6.92,"multiple":18,"impliedPrice":124.56,"sourceIds":["twse-close-3189","115Q3","ks-month","ks-expansion"]},{"id":"pe-bear-24","epsBasis":"forecast","period":"2027F","scenario":"bear","eps":6.92,"multiple":24,"impliedPrice":166.08,"sourceIds":["twse-close-3189","115Q3","ks-month","ks-expansion"]},{"id":"pe-bear-30","epsBasis":"forecast","period":"2027F","scenario":"bear","eps":6.92,"multiple":30,"impliedPrice":207.6,"sourceIds":["twse-close-3189","115Q3","ks-month","ks-expansion"]},{"id":"pe-bear-36","epsBasis":"forecast","period":"2027F","scenario":"bear","eps":6.92,"multiple":36,"impliedPrice":249.12,"sourceIds":["twse-close-3189","115Q3","ks-month","ks-expansion"]},{"id":"pe-house-base-18","epsBasis":"forecast","period":"2027F","scenario":"consensus","eps":18.41,"multiple":18,"impliedPrice":331.38,"sourceIds":["twse-close-3189","115Q3","ks-month","ks-expansion"]},{"id":"pe-house-base-24","epsBasis":"forecast","period":"2027F","scenario":"consensus","eps":18.41,"multiple":24,"impliedPrice":441.84,"sourceIds":["twse-close-3189","115Q3","ks-month","ks-expansion"]},{"id":"pe-house-base-30","epsBasis":"forecast","period":"2027F","scenario":"consensus","eps":18.41,"multiple":30,"impliedPrice":552.3,"sourceIds":["twse-close-3189","115Q3","ks-month","ks-expansion"]},{"id":"pe-house-base-36","epsBasis":"forecast","period":"2027F","scenario":"consensus","eps":18.41,"multiple":36,"impliedPrice":662.76,"sourceIds":["twse-close-3189","115Q3","ks-month","ks-expansion"]},{"id":"pe-bull-18","epsBasis":"forecast","period":"2027F","scenario":"bull","eps":28.53,"multiple":18,"impliedPrice":513.54,"sourceIds":["twse-close-3189","115Q3","ks-month","ks-expansion"]},{"id":"pe-bull-24","epsBasis":"forecast","period":"2027F","scenario":"bull","eps":28.53,"multiple":24,"impliedPrice":684.72,"sourceIds":["twse-close-3189","115Q3","ks-month","ks-expansion"]},{"id":"pe-bull-30","epsBasis":"forecast","period":"2027F","scenario":"bull","eps":28.53,"multiple":30,"impliedPrice":855.9,"sourceIds":["twse-close-3189","115Q3","ks-month","ks-expansion"]},{"id":"pe-bull-36","epsBasis":"forecast","period":"2027F","scenario":"bull","eps":28.53,"multiple":36,"impliedPrice":1027.08,"sourceIds":["twse-close-3189","115Q3","ks-month","ks-expansion"]}]}}','cf896a984acdf2cd195bd44350d38442b587759a329bf83a91a46e4dc972005e','2026-12-02')
ON CONFLICT(id) DO UPDATE SET report_id=excluded.report_id,company_id=excluded.company_id,as_of_date=excluded.as_of_date,review_status=excluded.review_status,l2_status=excluded.l2_status,payload_json=excluded.payload_json,payload_hash=excluded.payload_hash,updated_at=excluded.updated_at;


-- Remove stale rows only after all canonical rows have been upserted.

DELETE FROM research_financial_actuals WHERE company_id='kinsus-3189' AND id NOT IN ('ks-2023fy','ks-2024fy','ks-2025fy','ks-2025q4','ks-2026q1','ks-2026q2','ks-2026q3');

DELETE FROM research_monthly_revenue WHERE company_id='kinsus-3189' AND id NOT IN ('ks-mo-1','ks-mo-2','ks-mo-3','ks-mo-4','ks-mo-5','ks-mo-6','ks-mo-7','ks-mo-8','ks-mo-9','ks-mo-10');

DELETE FROM research_segments WHERE company_id='kinsus-3189' AND id NOT IN ('ks-seg-0','ks-seg-1');

DELETE FROM research_forecasts WHERE company_id='kinsus-3189' AND id NOT IN ('ks-2026-bear','ks-2026-base','ks-2026-bull','ks-2027-bear','ks-2027-base','ks-2027-bull');

DELETE FROM research_capacity_events WHERE company_id='kinsus-3189' AND id NOT IN ('ks-cap-event');

DELETE FROM research_catalysts WHERE company_id='kinsus-3189' AND id NOT IN ('ks-cat');

DELETE FROM research_risks WHERE company_id='kinsus-3189' AND id NOT IN ('ks-risk-cash','ks-yield','ks-risk-dilution');

DELETE FROM research_signal_rules WHERE company_id='kinsus-3189' AND id NOT IN ('ks-rule-gm','ks-rule-fcf');

DELETE FROM research_signal_snapshots WHERE company_id='kinsus-3189' AND id NOT IN ('ks-obs-gm','ks-obs-fcf');

DELETE FROM research_sources WHERE company_id='kinsus-3189' AND id NOT IN ('113Q4','114Q4','115Q1','115Q2','115Q3','ks-month','ks-expansion','twse-close-3189','ks-nvidia');

DELETE FROM research_reports WHERE company_id='kinsus-3189' AND id NOT IN ('kinsus-3189-v1');

DELETE FROM research_report_sections WHERE report_id='kinsus-3189-v1' AND id NOT IN ('ks-sec-1','ks-sec-2','ks-sec-3','ks-sec-4','ks-sec-5','ks-sec-6','ks-sec-7','ks-sec-8','ks-sec-9','ks-sec-10','ks-sec-11','ks-sec-12','ks-sec-13','ks-sec-14','kinsus-3189-v1-dashboard');
