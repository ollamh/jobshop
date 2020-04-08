from datetime import datetime

from unittest import TestCase

from my_application.flexible_job_solver import FlexibleJobShop, AssignedTaskType


class MyApplicationTest(TestCase):

    def setUp(self) -> None:
        self.configuration = {
            'resources': ['GF', 'BN', 'BV'],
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

        # TODO: Currently we set duration time in hours for easier testing
        self.jobs = [
            {"tasks": [('GF', 14)], "priority": 1},
            {"tasks": [('GF', 13)], "priority": 1},
            {"tasks": [('GF', 15)], "priority": 1},
            {"tasks": [('GF', 17)], "priority": 1}
        ]

    def test_capacity(self):
        fjs = FlexibleJobShop(self.configuration, self.jobs)
        fjs.prepare_data()
        fjs.apply_constraints()
        fjs.set_objective()
        fjs.run_solver()
        fjs.prepare_output()

        self.assertDictEqual(fjs.solution, {
            (0, 0): AssignedTaskType(machine='GF', start=41, duration=46, end=87),
            (1, 0): AssignedTaskType(machine='GF', start=9, duration=30, end=39),
            (2, 0): AssignedTaskType(machine='GF', start=9, duration=32, end=41),
            (3, 0): AssignedTaskType(machine='GF', start=39, duration=49, end=88)
        })

    def test_capacity_one(self):
        self.configuration.update({
            'capacity': {'GF': 1},
            'horizon_days': 10
        })

        fjs = FlexibleJobShop(self.configuration, self.jobs)
        fjs.prepare_data()
        fjs.apply_constraints()
        fjs.set_objective()
        fjs.run_solver()
        fjs.prepare_output()

        self.assertDictEqual(fjs.solution, {
            (0, 0): AssignedTaskType(machine='GF', start=41, duration=46, end=87),
            (1, 0): AssignedTaskType(machine='GF', start=185, duration=44, end=229),
            (2, 0): AssignedTaskType(machine='GF', start=9, duration=32, end=41),
            (3, 0): AssignedTaskType(machine='GF', start=87, duration=98, end=185)
        })
