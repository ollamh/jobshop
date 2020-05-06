from datetime import datetime
from unittest import TestCase

import logging
logging.basicConfig(level=logging.DEBUG)

from coralengine.solvers.flexible_job_shop import FlexibleJobShop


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

        self.jobs = [
            {"tasks": [('XEIK', 4), ('F_XEIK', 1), ('T2', 2)], "priority": 2},
            {"tasks": [('XEIK', 7), ('BR', 9), ('T2', 3)], "priority": 2},
            {"tasks": [('XEIK', 4), ('F_XEIK', 1), ('T2', 2)], "priority": 1},
            {"tasks": [('BR', 57), ('BR', 2), ('T2', 9)], "priority": 1},
            {"tasks": [('WJPS', 19), ('T2', 3)], "priority": 1},
            {"tasks": [('GF', 3), ('XEIK', 5), ('F_XEIK', 1), ('T2', 2)], "priority": 1},
            {"tasks": [('XEIK', 4), ('F_XEIK', 1), ('T2', 2)], "priority": 1},
            {"tasks": [('WJPS', 22), ('T1', 3)], "priority": 1},
            {"tasks": [('ACC', 31), ('T1', 4)], "priority": 1},
            {"tasks": [('F_XEIK', 1), ('T1', 6)], "priority": 1},
            {"tasks": [('GF', 3), ('WJPS', 18), ('WJPS', 18), ('T2', 3), ('T2', 3)], "priority": 2},
            {"tasks": [('GF', 3), ('WJPS', 22), ('T2', 3)], "priority": 2},
            {"tasks": [('GF', 3), ('XEIK', 5), ('F_XEIK', 1), ('T2', 2)], "priority": 1},
            {"tasks": [('GF', 3), ('XEIK', 8), ('F_XEIK', 1), ('T2', 4)], "priority": 1},
            {"tasks": [('GF', 3), ('WJPS', 25), ('T2', 9)], "priority": 1},
            {"tasks": [('GF', 3), ('BR', 28), ('T2', 4)], "priority": 1},
            {"tasks": [('GF', 3), ('XEIK', 7), ('F_XEIK', 1), ('T2', 3)], "priority": 1},
            {"tasks": [('GF', 3), ('XEIK', 4), ('F_XEIK', 1), ('T2', 2)], "priority": 1},
            {"tasks": [('BV', 24), ('T2', 6)], "priority": 1},
            {"tasks": [('BV', 12), ('T2', 5)], "priority": 1},
            {"tasks": [('GF', 3), ('XEIK', 7), ('BR', 5), ('T2', 3)], "priority": 1},
            {"tasks": [('WJPS', 48), ('T2', 12)], "priority": 1},
            {"tasks": [('XEIK', 4), ('F_XEIK', 1), ('T2', 2)], "priority": 1},
            {"tasks": [('XEIK', 5), ('BR', 8), ('T2', 3)], "priority": 1},
            {"tasks": [('FLX_1', 9), ('T2', 9)], "priority": 1},
            {"tasks": [('FLX_1', 8), ('T2', 8)], "priority": 1},
            {"tasks": [('FLX_1', 4), ('T2', 4)], "priority": 1}
        ]

    def test_juliagraf_demo(self):
        fjs = FlexibleJobShop(self.configuration, self.jobs)
        fjs.prepare_data()
        fjs.apply_constraints()
        fjs.set_objective()
        fjs.run_solver()
        fjs.prepare_output()
        self.assertIsNotNone(fjs.solution)
        self.assertEqual(fjs.solver.ObjectiveValue(), 235)
