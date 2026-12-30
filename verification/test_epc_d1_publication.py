import pathlib,sqlite3,unittest
ROOT=pathlib.Path(__file__).resolve().parent.parent

class EpcD1BindingTests(unittest.TestCase):
    def test_actual_migrations_synthetic_only(self):
        db=sqlite3.connect(":memory:");db.execute("PRAGMA foreign_keys=ON")
        for path in ("db/migrations/0001_research_p0.sql","db/migrations/0002_research_runs.sql"):
            db.executescript((ROOT/path).read_text(encoding="utf-8-sig"))
        for i in ("old","new","other"):
            db.execute("INSERT INTO research_companies(id,ticker,market,name,slug,created_at,updated_at) VALUES(?,?,?,?,?,?,?)",(i,i,"synthetic",i,i,"2026-01-01","2026-01-01"))
            db.execute("INSERT INTO research_reports(id,company_id,title,slug,status,version,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?)",(i+"-report",i,"synthetic",i,"published","1.1.0" if i=="new" else "1.0.0","2026-01-01","2026-01-01"))
            db.execute("INSERT INTO research_runs VALUES(?,?,?,?,?,?,?,?,?,?,?)",(i+"-run",i,"2026-01-01","1.1.0" if i=="new" else "1.0.0","imported",("a" if i=="old" else "e" if i=="new" else "f")*64,"b"*64,"c"*64,"d"*64,"{}","2026-01-01"))
        old=db.execute("SELECT * FROM research_runs WHERE id='old-run'").fetchone()
        for name in ("0005_research_package_extensions.sql","0006_research_epc_publication_bindings.sql"):
            db.executescript((ROOT/"research_system/migrations-proposed"/name).read_text(encoding="utf-8-sig"))
        db.execute("INSERT INTO research_package_extensions VALUES(?,?,?,?)",("new-run","1.1.0","e"*64,"{}"))
        good=("new-run","new-report","1.1.0","published","e"*64,"d"*64,"1"*64,"2"*64)
        for bad in [("missing",*good[1:]),(good[0],"other-report",*good[2:]),(*good[:2],"1.1.1",*good[3:]),(*good[:3],"draft",*good[4:]),(*good[:4],"f"*64,*good[5:]),(*good[:5],"f"*64,*good[6:]),(*good[:6],"x"*64,good[-1]),(*good[:-1],"bad")]:
            with self.subTest(bad=bad),self.assertRaises(sqlite3.IntegrityError):db.execute("INSERT INTO research_package_extension_publications VALUES(?,?,?,?,?,?,?,?)",bad)
        db.execute("INSERT INTO research_package_extension_publications VALUES(?,?,?,?,?,?,?,?)",good)
        db.execute("INSERT OR IGNORE INTO research_package_extension_publications VALUES(?,?,?,?,?,?,?,?)",good)
        self.assertEqual([good],db.execute("SELECT * FROM research_package_extension_publications").fetchall())
        self.assertEqual(old,db.execute("SELECT * FROM research_runs WHERE id='old-run'").fetchone())
        for sql in ("UPDATE research_package_extension_publications SET extension_hash='"+"f"*64+"'","UPDATE research_runs SET report_hash='"+"f"*64+"' WHERE id='new-run'","UPDATE research_runs SET research_version='2.0.0' WHERE id='new-run'","DELETE FROM research_package_extensions WHERE run_id='new-run'"):
            with self.assertRaises(sqlite3.IntegrityError):db.execute(sql)
