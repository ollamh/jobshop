from copy import deepcopy
from datetime import datetime
from unittest import TestCase, skip

import logging
logging.basicConfig(level=logging.DEBUG)

from coralengine.solvers.flexible_job_shop import FlexibleJobShop, AssignedTaskType, InvalidConfiguration

from coralengine.common.utils import get_solution_by_resource
from coralengine.common.plotter import ResourcePlotter


class JuliagrafDemoTest(TestCase):

    def setUp(self) -> None:
        self.configuration = {
            'resources': [
                'ACC', 'BR', 'BV', 'FLX_1', 'F_XEIK',
                'GF', 'T1', 'T2', 'WJPS', 'XEIK'
            ],
            'capacity': {'GF': 2},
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
                    # '0': [(2, 24)],
                    # '1': [(2, 24)],
                    # '2': [(2, 24)],
                    # '3': [(2, 24)],
                    # '4': [(2, 24)],
                },
                'ACC': {
                    '0': [(0, 24)],
                    '1': [(0, 24)],
                    '2': [(0, 24)],
                    '3': [(0, 24)],
                    '4': [(0, 24)],
                },
                'BR': {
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
                'FLX_1': {
                    '0': [(0, 24)],
                    '1': [(0, 24)],
                    '2': [(0, 24)],
                    '3': [(0, 24)],
                    '4': [(0, 24)],
                },
                'F_XEIK': {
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
                'WJPS': {
                    '0': [(0, 24)],
                    '1': [(0, 24)],
                    '2': [(0, 24)],
                    '3': [(0, 24)],
                    '4': [(0, 24)],
                },
                'XEIK': {
                    '0': [(0, 24)],
                    '1': [(0, 24)],
                    '2': [(0, 24)],
                    '3': [(0, 24)],
                    '4': [(0, 24)],
                }
            }
        }

        self.jobs = {
            'fixed_tasks': [],
            'jobs': [
                {"tasks": [('XEIK', 4), ('F_XEIK', 0.5), ('T2', 2)], "priority": 1},  # 0
                {"tasks": [('XEIK', 7), ('BR', 9), ('T2', 3)], "priority": 1},  # 1
                {"tasks": [('XEIK', 4), ('F_XEIK', 1), ('T2', 2)], "priority": 1},  # 2
                {"tasks": [('BR', 57), ('BR', 2), ('T2', 9)], "priority": 1},  # 3
                {"tasks": [('WJPS', 19), ('T2', 3)], "priority": 1},  # 4
                {"tasks": [('GF', 3), ('XEIK', 5), ('F_XEIK', 1), ('T2', 2)], "priority": 1},  # 5
                {"tasks": [('XEIK', 4), ('F_XEIK', 1), ('T2', 2)], "priority": 1},  # 6
                {"tasks": [('WJPS', 22), ('T1', 3)], "priority": 1},  # 7
                {"tasks": [('ACC', 31), ('T1', 4)], "priority": 1},  # 8
                {"tasks": [('F_XEIK', 1), ('T1', 6)], "priority": 1},  # 9
                {"tasks": [('GF', 3), ('WJPS', 18), ('WJPS', 18), ('T2', 3), ('T2', 3)], "priority": 1},  # 10
                {"tasks": [('GF', 3), ('WJPS', 22), ('T2', 3)], "priority": 1},  # 11
                {"tasks": [('GF', 3), ('XEIK', 5), ('F_XEIK', 1), ('T2', 2)], "priority": 1},  # 12
                {"tasks": [('GF', 3), ('XEIK', 8), ('F_XEIK', 1), ('T2', 4)], "priority": 1},  # 13
                {"tasks": [('GF', 3), ('WJPS', 25), ('T2', 9)], "priority": 1},  # 14
                {"tasks": [('GF', 3), ('BR', 28), ('T2', 4)], "priority": 1},  # 15
                {"tasks": [('GF', 3), ('XEIK', 7), ('F_XEIK', 1), ('T2', 3)], "priority": 1},  # 16
                {"tasks": [('GF', 3), ('XEIK', 4), ('F_XEIK', 1), ('T2', 2)], "priority": 1},  # 17
                {"tasks": [('BV', 24), ('T2', 6)], "priority": 1},  # 18
                {"tasks": [('BV', 12), ('T2', 5)], "priority": 1},  # 19
                {"tasks": [('GF', 3), ('XEIK', 7), ('BR', 5), ('T2', 3)], "priority": 1},  # 20
                {"tasks": [('WJPS', 48), ('T2', 12)], "priority": 1},  # 21
                {"tasks": [('XEIK', 4), ('F_XEIK', 1), ('T2', 2)], "priority": 1},  # 22
                {"tasks": [('XEIK', 5), ('BR', 8), ('T2', 3)], "priority": 1},  # 23
                {"tasks": [('FLX_1', 9), ('T2', 9)], "priority": 1},  # 24
                {"tasks": [('FLX_1', 8), ('T2', 8)], "priority": 1},  # 25
                {"tasks": [('FLX_1', 4), ('T2', 4)], "priority": 1}  # 26
            ]
        }

    def test_juliagraf_demo(self):
        fjs = FlexibleJobShop(self.configuration, self.jobs)
        fjs.run()
        self.assertIsNotNone(fjs.solution)
        self.assertEqual(fjs.solver.ObjectiveValue(), 223.0 * 6)

    def test_plotter(self):
        fjs = FlexibleJobShop(self.configuration, self.jobs)
        fjs.run()
        # fjs.print_plotter()
        plotter = ResourcePlotter(fjs.solution)
        plotter.plot()

    def test_fixed_tasks(self):
        jobs = deepcopy(self.jobs)
        jobs.update({
            'fixed_tasks': [
                ('unique_id1', None, None, 'GF', datetime(2020, 5, 4, 11, 0, 0), datetime(2020, 5, 4, 13, 0, 0)),
                ('unique_id2', None, None, 'GF', datetime(2020, 5, 5, 9, 30, 0), datetime(2020, 5, 5, 13, 30, 0))
            ],
            'jobs': [
                {"tasks": [('GF', 3)], "priority": 1},  # 0
                {"tasks": [('GF', 4)], "priority": 1},  # 1
                {"tasks": [('GF', 4)], "priority": 1},  # 2
            ],
            'resource_calendar_start': datetime(2020, 5, 4)
        })
        configuration = deepcopy(self.configuration)
        configuration.update({
            'capacity': {},
            'tick': 1
        })
        fjs = FlexibleJobShop(configuration, jobs)
        fjs.run()
        # plotter = ResourcePlotter(fjs.solution)
        # plotter.plot()
        self.assertEqual(
            AssignedTaskType(machine='GF', start=11.0, duration=2.0, end=13.0),
            fjs.solution[('unique_id1', 0)]
        )
        self.assertEqual(
            AssignedTaskType(machine='GF', start=34.0, duration=4.0, end=38.0),
            fjs.solution[('unique_id2', 0)]
        )

    def test_invalid_fixed_tasks_ids(self):
        jobs = deepcopy(self.jobs)
        jobs.update({
            'fixed_tasks': [
                ('non_unique_id', None, None, 'GF', datetime(2020, 5, 4, 11, 0, 0), datetime(2020, 5, 4, 13, 0, 0)),
                ('non_unique_id', None, None, 'GF', datetime(2020, 5, 5, 9, 30, 0), datetime(2020, 5, 5, 13, 30, 0))
            ],
            'jobs': [
                {"tasks": [('GF', 3)], "priority": 1},  # 0
                {"tasks": [('GF', 4)], "priority": 1},  # 1
                {"tasks": [('GF', 4)], "priority": 1},  # 2
            ],
            'resource_calendar_start': datetime(2020, 5, 4)
        })
        configuration = deepcopy(self.configuration)
        configuration.update({
            'capacity': {},
            'tick': 1
        })
        with self.assertRaises(InvalidConfiguration):
            fjs = FlexibleJobShop(configuration, jobs)
