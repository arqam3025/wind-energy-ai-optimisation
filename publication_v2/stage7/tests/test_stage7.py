import unittest

import numpy as np
import pandas as pd

from publication_v2.stage4.features import LABELS
from publication_v2.stage7 import experiment as e


class EventWeights(unittest.TestCase):
    def table(self):
        # power now 1000; horizon levels step by +100, +300, -50, -250, 0, +201
        levels = [1000, 1100, 1400, 1350, 1100, 1100, 1301]
        return pd.DataFrame([dict(power_kw=levels[0], **{lab: levels[i + 1] for i, lab in enumerate(LABELS)})])

    def test_event_is_the_step_ending_at_each_horizon(self):
        np.testing.assert_array_equal(e.event_indicator(self.table())[0], [0, 1, 0, 1, 0, 1])

    def test_threshold_equality_is_not_an_event(self):
        t = self.table()
        t[LABELS[0]] = 1200.0  # step of exactly 200 kW
        self.assertEqual(e.event_indicator(t)[0, 0], 0)

    def test_beta_zero_gives_unit_weights(self):
        np.testing.assert_array_equal(e.weights(self.table(), 0.0), np.ones((1, len(LABELS))))
        np.testing.assert_array_equal(e.weights(self.table(), 3.0)[0], [1, 4, 1, 4, 1, 4])

    def test_no_stage_reads_validation_or_sealed_years(self):
        years = {y for fit, ev in e.STAGES.values() for y in fit + ev}
        self.assertLessEqual(max(years), 2023)
        self.assertEqual(e.ALLOW, ('development',))


if __name__ == '__main__':
    unittest.main()
