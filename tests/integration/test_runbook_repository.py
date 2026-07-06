import unittest

from incident_copilot.rag.repository import RunbookRepository


class RunbookRepositoryTests(unittest.IsolatedAsyncioTestCase):
    async def test_search_returns_connection_pool_runbook(self):
        docs = await RunbookRepository().search("tenant-a", "connection pool")
        self.assertEqual(docs[0].document_id, "RUNBOOK-DB-POOL")


if __name__ == "__main__":
    unittest.main()

