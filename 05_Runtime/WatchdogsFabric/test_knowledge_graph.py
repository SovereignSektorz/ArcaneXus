import tempfile, unittest
from pathlib import Path
try:
    from .knowledge_graph import KnowledgeGraph
except ImportError:
    from knowledge_graph import KnowledgeGraph

class GraphTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.g=KnowledgeGraph(Path(self.tmp.name)/"graph.db")
    def tearDown(self):
        self.g.close(); self.tmp.cleanup()
    def test_entities_edges_and_provenance(self):
        a=self.g.add_entity("device","XCOVER_PRO_EDGE",{"platform":"Android"},"local-inventory")
        b=self.g.add_entity("service","Ollama",{"port":11434},"loopback-probe")
        self.g.add_edge(a,"HOSTS",b,"local-observation")
        view=self.g.neighborhood(a)
        self.assertEqual(view["edges"][0]["target_name"],"Ollama")
        self.assertEqual(view["entity"]["source"],"local-inventory")
    def test_search(self):
        self.g.add_entity("service","Ollama")
        self.assertEqual(len(self.g.search("Olla")),1)
    def test_rejects_missing_edge_endpoint(self):
        a=self.g.add_entity("device","XCover")
        with self.assertRaises(KeyError): self.g.add_edge(a,"CONNECTS_TO","missing")
if __name__=="__main__": unittest.main()
