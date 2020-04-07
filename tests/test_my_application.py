from unittest import TestCase

from my_application.flexible_job_solver import FlexibleJobShop, AssignedTaskType


class MyApplicationTest(TestCase):

    def test_capacity(self):
        self.configuration = {
            'resources': ['GF', 'BN', 'BV'],
            'capacity': {'GF': 2},
            'warmups': {'GF': 0, 'BN': 0},
            'shutdowns': {'GF': 0, 'BN': 0},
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
            },
            'force_ranges': [
                (15, 19), (20, 24), (39, 43), (44, 48), (63, 67), (68, 72),
                (87, 91), (92, 95), (159, 163), (164, 168)
            ]
        }

        # TODO: Currently we set duration time in hours for easier testing
        self.jobs = [
            {"tasks": [('GF', 14)], "priority": 1},
            {"tasks": [('GF', 13)], "priority": 1},
            {"tasks": [('GF', 15)], "priority": 1},
            {"tasks": [('GF', 17)], "priority": 1}
        ]

        fjs = FlexibleJobShop(self.configuration, self.jobs)
        fjs.prepare_data()
        fjs.apply_constraints()
        fjs.set_objective()
        fjs.run_solver()
        fjs.prepare_output()

        self.assertDictEqual(fjs.solution, {
            (0, 0): AssignedTaskType(machine='GF', start=47, duration=46, end=93),
            (1, 0): AssignedTaskType(machine='GF', start=64, duration=30, end=94),
            (2, 0): AssignedTaskType(machine='GF', start=15, duration=32, end=47),
            (3, 0): AssignedTaskType(machine='GF', start=15, duration=49, end=64)
        })

        # with priority 3-2-2-1
        # self.assertDictEqual(fjs.solution, {
        #     (0, 0): AssignedTaskType(machine='GF', start=15, duration=31, end=46),
        #     (1, 0): AssignedTaskType(machine='GF', start=66, duration=94, end=160),
        #     (2, 0): AssignedTaskType(machine='GF', start=16, duration=32, end=48),
        #     (3, 0): AssignedTaskType(machine='GF', start=46, duration=49, end=95)
        # })
