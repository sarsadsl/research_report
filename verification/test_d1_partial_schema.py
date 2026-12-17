"""Exercise the production-compatible migration and actual generated MPI seed."""
import pathlib
import sqlite3
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
MIGRATIONS = ROOT / "db" / "migrations"

class D1PartialSchemaTest(unittest.TestCase):
    def test_existing_rows_and_partial_seed(self):
        with sqlite3.connect(":memory:") as db:
            db.execute("pragma foreign_keys=on")
            for name in ["0001_research_p0.sql", "0002_research_runs.sql", "0003_research_earnings_quality.sql"]:
                db.executescript((MIGRATIONS / name).read_text(encoding="utf-8"))
            db.executescript((ROOT / "db/seed/3017.sql").read_text(encoding="utf-8"))
            rows = db.execute("select * from research_earnings_quality order by id").fetchall()
            self.assertTrue(rows)
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("update research_earnings_quality set l2_status='PARTIAL'")
            db.rollback()
            db.executescript((MIGRATIONS / "0004_research_earnings_quality_partial.sql").read_text(encoding="utf-8"))
            self.assertEqual(rows, db.execute("select * from research_earnings_quality order by id").fetchall())
            db.executescript((ROOT / "db/seed/6223.sql").read_text(encoding="utf-8"))
            self.assertEqual(("PARTIAL","PARTIAL"), db.execute("""
                select e.l2_status,json_extract(e.payload_json,'$.l2.status')
                from research_earnings_quality e join research_reports r on e.report_id=r.id
                where r.slug='mpi-6223'""").fetchone())
            self.assertEqual([], db.execute("pragma foreign_key_check").fetchall())
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("update research_earnings_quality set l2_status='BOGUS'")
if __name__ == "__main__":
    unittest.main()
