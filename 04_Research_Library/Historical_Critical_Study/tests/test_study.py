import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import study
class StudyTests(unittest.TestCase):
 def test_corpus_integrity(self):
  d=study.load(); self.assertEqual(len(d["case_studies"]),8)
 def test_search(self):
  r=study.search(study.load(),"Merneptah")
  self.assertTrue(any(x["id"]=="EXODUS" for x in r))
 def test_critical_cautions(self):
  d=study.load(); self.assertTrue(all(x["caution"] for x in d["case_studies"]))
 def test_export(self):
  self.assertIn("Epistemic limits",study.markdown(study.load()))
if __name__=="__main__": unittest.main()
