import unittest
from syntra_plugin_core.adapters import (
    AdapterRegistry, ApprovalRequired, CoderAdapter, Context7Adapter,
    GitHubAdapter, PluginAdapter, UnsupportedAction,
)

class FakeClient:
    def get_repository(self, **kwargs): return {"name": kwargs["name"]}
    def get_file(self, **kwargs): return {"path": kwargs["path"]}
    def draft_code(self, **kwargs): return {"draft": kwargs["prompt"]}
    def search_docs(self, **kwargs): return {"query": kwargs["query"]}

class AdapterTests(unittest.TestCase):
    def setUp(self):
        self.client=FakeClient()
    def test_github_read_action(self):
        adapter=GitHubAdapter(self.client)
        result=adapter.execute("get_repository",{"name":"SYNTRA-Ecosystem"},allow_external_data=True)
        self.assertEqual(result.data["name"],"SYNTRA-Ecosystem")
        self.assertEqual(result.mode,"read_only")
    def test_external_consent_required(self):
        with self.assertRaises(ApprovalRequired):
            GitHubAdapter(self.client).execute("get_file",{"path":"README.md"})
    def test_write_action_not_allowlisted(self):
        with self.assertRaises(UnsupportedAction):
            GitHubAdapter(self.client).execute("push_commit",{},allow_external_data=True)
    def test_coder_draft(self):
        result=CoderAdapter(self.client).execute("draft_code",{"prompt":"write a unit test"},allow_external_data=True)
        self.assertEqual(result.data["draft"],"write a unit test")\n        self.assertEqual(result.mode,"provider_request")
    def test_context7_docs(self):
        result=Context7Adapter(self.client).execute("search_docs",{"query":"sqlite"},allow_external_data=True)
        self.assertEqual(result.data["query"],"sqlite")
    def test_registry_duplicate_rejected(self):
        registry=AdapterRegistry()
        registry.register(GitHubAdapter(self.client))
        with self.assertRaises(ValueError):
            registry.register(GitHubAdapter(self.client))
    def test_registry_unknown_rejected(self):
        with self.assertRaises(KeyError):
            AdapterRegistry().get("missing")
    def test_invalid_adapter_rejected(self):
        with self.assertRaises(TypeError):
            AdapterRegistry().register(object())

if __name__=="__main__":
    unittest.main()
