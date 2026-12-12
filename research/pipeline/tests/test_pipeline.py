import tempfile
import unittest
from pathlib import Path
from omnis_research.__main__ import connect, export_data, key_for, norm_doi, store_paper

class PipelineTests(unittest.TestCase):
    def test_doi_normalization(self):
        self.assertEqual(norm_doi("https://doi.org/10.5555/TEST"), "10.5555/test")
        self.assertEqual(key_for({"doi":"doi:10.5555/TEST"}), "doi:10.5555/test")

    def test_dedup_and_discovery_trail(self):
        with tempfile.TemporaryDirectory() as temp:
            with connect(Path(temp)/"papers.sqlite3") as db:
                paper={"doi":"10.5555/test", "title":"Test paper", "year":2025, "authors":[]}
                self.assertTrue(store_paper(db,paper,"query A","fixture"))
                self.assertTrue(store_paper(db,paper,"query B","fixture"))
                self.assertEqual(db.execute("SELECT count(*) FROM papers").fetchone()[0],1)
                self.assertEqual(db.execute("SELECT count(*) FROM discoveries").fetchone()[0],2)

    def test_export_manifest(self):
        with tempfile.TemporaryDirectory() as temp:
            with connect(Path(temp)/"papers.sqlite3") as db:
                manifest=export_data(db,Path(temp)/"exports")
                self.assertIn("papers.csv",manifest)
                self.assertEqual(len(manifest["papers.csv"]),64)
                self.assertTrue((Path(temp)/"exports"/"MANIFEST.sha256.json").is_file())


    def test_claim_provenance_and_failed_experiment(self):
        from types import SimpleNamespace
        from omnis_research.__main__ import record_claim, record_experiment
        with tempfile.TemporaryDirectory() as temp:
            with connect(Path(temp)/"ledger.sqlite3") as db:
                paper={"doi":"10.5555/ledger","title":"Ledger fixture","year":2026,"authors":[]}
                store_paper(db,paper,"fixture","fixture")
                key="doi:10.5555/ledger"
                record_claim(db,SimpleNamespace(paper_key=key,claim="Reported improvement",
                    metric="accuracy",value="0.8",baseline="baseline-a",
                    type="reported",status="unreviewed",notes="Not reproduced"))
                record_experiment(db,SimpleNamespace(id="EXP-FAIL-001",project="DMK",paper_key=key,
                    hypothesis="Method improves baseline",dataset="synthetic",
                    baseline="baseline-a",metric="accuracy",result="No improvement",
                    outcome="fail",commit="deadbeef",environment="Python 3.12",
                    artifact=None,notes="Retained negative result"))
                self.assertEqual(db.execute("SELECT evidence_type,verification_status FROM claims").fetchone(),
                    ("reported","unreviewed"))
                self.assertEqual(db.execute("SELECT outcome FROM experiments").fetchone()[0],"fail")

if __name__=="__main__":
    unittest.main()
