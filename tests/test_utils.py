from datetime import datetime
from copy import deepcopy

from unittest import TestCase

from coralengine.common.utils import (
    find_horizon_per_resource,
    get_resource_schedule,
    subtract_ranges
)

from coralengine.solvers.flexible_job_shop import FixedTaskType

class UtilsTest(TestCase):

    def setUp(self) -> None:
        self.configuration = {
            'resources': ['GF', 'BN', 'BV'],
            'capacity': {'GF': 2},
            'tick': 6,
            'warmups': {'GF': 0, 'BN': 0},
            'shutdowns': {'GF': 0, 'BN': 0},
            'resource_calendar_start': datetime(2020, 4, 6),
            'resource_calendar': {
                'GF': {
                    '0': [(9, 13), (14, 18)],  # Mon
                    '1': [(9, 13), (14, 18)],  # Tue
                    '2': [(9, 13), (14, 18)],  # Wed
                    '3': [(9, 13), (14, 18)],  # Thu
                    '4': [(9, 13), (14, 17)],  # Fri
                },
                'BN': {
                    '0': [(0, 24)],
                    '1': [(0, 24)],
                    '2': [(0, 24)],
                    '3': [(0, 24)],
                    '4': [(0, 24)],
                },
                'BV': {
                    '0': [(0, 24)],
                    '1': [(0, 24)],
                    '2': [(0, 24)],
                    '3': [(0, 24)],
                    '4': [(0, 24)],
                },
                'T1': {
                    '0': [(0, 24)],
                    '1': [(0, 24)],
                    '2': [(0, 24)],
                    '3': [(0, 24)],
                    '4': [(0, 24)],
                },
                'T2': {
                    '0': [(0, 24)],
                    '1': [(0, 24)],
                    '2': [(0, 24)],
                    '3': [(0, 24)],
                    '4': [(0, 24)],
                },
                'PK': {
                    '0': [(0, 24)],
                    '1': [(0, 24)],
                    '2': [(0, 24)],
                    '3': [(0, 24)],
                    '4': [(0, 24)],
                }
            }
        }

        self.fixed_tasks = [
            FixedTaskType(None, None, 'GF', datetime(2020, 4, 6, 11, 0, 0), datetime(2020, 4, 6, 13, 0, 0))
        ]

        self.jobs = [
            {"tasks": [('GF', 14)], "priority": 1},
            {"tasks": [('GF', 13)], "priority": 1},
            {"tasks": [('GF', 15)], "priority": 1},
            {"tasks": [('GF', 17)], "priority": 1}
        ]

    def test_subtract_periods(self):
        gf_horizon = find_horizon_per_resource(self.jobs).get('GF')
        results = get_resource_schedule(
            self.configuration['resource_calendar_start'],
            'GF', self.configuration['resource_calendar'],
            tick=self.configuration['tick'], hours=gf_horizon,
            breaks=self.fixed_tasks
        )
        self.assertEqual(results[0], (54, 66))
