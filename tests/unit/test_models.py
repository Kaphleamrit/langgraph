from datetime import datetime, timezone
import unittest

from pydantic import ValidationError

from incident_copilot.models.domain import IncidentInput


class IncidentInputTests(unittest.TestCase):
    def test_valid_incident(self):
        incident = IncidentInput(
            incident_id="INC-1",
            title="Outage",
            description="Checkout failures",
            service_name="payments-api",
            environment="production",
            reported_at=datetime.now(timezone.utc),
            reported_by="alice",
        )
        self.assertEqual(incident.service_name, "payments-api")

    def test_rejects_empty_title(self):
        with self.assertRaises(ValidationError):
            IncidentInput(
                incident_id="INC-1",
                title=" ",
                description="Checkout failures",
                service_name="payments-api",
                environment="production",
                reported_at=datetime.now(timezone.utc),
                reported_by="alice",
            )


if __name__ == "__main__":
    unittest.main()

