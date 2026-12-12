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

if __name__=="__main__":
    unittest.main()
