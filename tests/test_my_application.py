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
        self.assertEqual(fjs.solver.ObjectiveValue(), 88.0)

    def test_priority(self):
        jobs = [
            {"tasks": [('GF', 14)], "priority": 2},  # 4
            {"tasks": [('GF', 13)], "priority": 2},  # 2-3
            {"tasks": [('GF', 15)], "priority": 2},  # 2-3
            {"tasks": [('GF', 17)], "priority": 3}   # Goes first
        ]
        self.configuration.update({
            'capacity': {'GF': 1}
        })
        fjs = FlexibleJobShop(self.configuration, jobs)
        fjs.prepare_data()
        fjs.apply_constraints()
        fjs.set_objective()
        fjs.run_solver()
        fjs.prepare_output()
        self.assertDictEqual(fjs.solution, {
            (0, 0): AssignedTaskType(machine='GF', start=58, duration=31, end=89),
            (1, 0): AssignedTaskType(machine='GF', start=185, duration=44, end=229),
            (2, 0): AssignedTaskType(machine='GF', start=89, duration=96, end=185),
            (3, 0): AssignedTaskType(machine='GF', start=9, duration=49, end=58)
        })

    def test_priority_capacity_two(self):
        jobs = [
            {"tasks": [('GF', 14)], "priority": 2},  # 4
            {"tasks": [('GF', 13)], "priority": 2},  # 2-3
            {"tasks": [('GF', 15)], "priority": 2},  # 2-3
            {"tasks": [('GF', 17)], "priority": 3}   # Goes first
        ]
        self.configuration.update({
            'capacity': {'GF': 2}
        })
        fjs = FlexibleJobShop(self.configuration, jobs)
        fjs.prepare_data()
        fjs.apply_constraints()
        fjs.set_objective()
        fjs.run_solver()
        fjs.prepare_output()
        self.assertEqual(fjs.solver.ObjectiveValue(), 88.0)

    def test_capacity_one(self):
        self.configuration.update({
            'capacity': {'GF': 1}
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

        output = fjs.convert_solution()
        self.assertDictEqual(output, {
            (0, 0): {'start_date': datetime(2020, 4, 7, 17, 0), 'end_date': datetime(2020, 4, 9, 15, 0)},
            (1, 0): {'start_date': datetime(2020, 4, 13, 17, 0), 'end_date': datetime(2020, 4, 15, 13, 0)},
            (2, 0): {'start_date': datetime(2020, 4, 6, 9, 0), 'end_date': datetime(2020, 4, 7, 17, 0)},
            (3, 0): {'start_date': datetime(2020, 4, 9, 15, 0), 'end_date': datetime(2020, 4, 13, 17, 0)}}
        )

    def test_already_running_task(self):
        self.configuration.update({
            'capacity': {'GF': 1}
        })
        jobs = [
            {"tasks": [('GF', 14), ('BN', 20)], "priority": 1, "running": {"time_left": 6}},
            {"tasks": [('GF', 15)], "priority": 2},
            {"tasks": [('GF', 17)], "priority": 3}
        ]
        fjs = FlexibleJobShop(self.configuration, jobs)
        fjs.prepare_data()
        fjs.apply_constraints()
        fjs.set_objective()
        fjs.run_solver()
        fjs.prepare_output()
        fjs.print_plotter()
        import pudb;pudb.set_trace()
