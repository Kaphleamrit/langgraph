import unittest

from incident_copilot.api.app import demo_incident


class ApiContractTests(unittest.TestCase):
    def test_demo_incident_matches_api_model(self):
        self.assertEqual(demo_incident().incident_id, "INC-1001")


if __name__ == "__main__":
    unittest.main()

