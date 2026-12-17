import unittest
from datetime import datetime, timezone
from metric import sample


class MetricTest(unittest.TestCase):
    def test_isolated_stream(self):
        point = sample("example", "run-1", datetime.now(timezone.utc)).metric_data[0]
        self.assertEqual(point.namespace, "soc_pilot")
        self.assertEqual(point.name, "TableOnePilot")
        self.assertEqual(point.dimensions["resourceId"], "run-1")
        self.assertEqual(len(point.dimensions), 6)
        self.assertEqual(point.datapoints[0].value, 1)
