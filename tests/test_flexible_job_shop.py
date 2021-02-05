from datetime import datetime
from copy import deepcopy

from unittest import TestCase

from coralengine.common.utils import get_solution_by_resource, convert_solution
from coralengine.solvers.flexible_job_shop import FlexibleJobShop, AssignedTaskType, InvalidConfiguration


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
        self.jobs = {
            'jobs': [
                {"tasks": [('GF', 14)], "priority": 1},
                {"tasks": [('GF', 13)], "priority": 1},
                {"tasks": [('GF', 15)], "priority": 1},
                {"tasks": [('GF', 17)], "priority": 1}
            ]
        }

    def test_resource_calendar_start_string(self):
        self.configuration['resource_calendar_start'] = "2020-04-06 09:00:00"
        fjs = FlexibleJobShop(self.configuration, self.jobs)
        fjs.run()

    def test_capacity(self):
        fjs = FlexibleJobShop(self.configuration, self.jobs)
        fjs.run()
        self.assertEqual(fjs.solver.ObjectiveValue() / 6, 88.0)

    def test_priority(self):
        jobs = {
            'jobs':[
            {"tasks": [('GF', 14)], "priority": 2},  # 4
            {"tasks": [('GF', 13)], "priority": 2},  # 2-3
            {"tasks": [('GF', 15)], "priority": 2},  # 2-3
            {"tasks": [('GF', 17)], "priority": 3}   # Goes first
        ]}
        configuration = deepcopy(self.configuration)
        configuration.update({
            'capacity': {}
        })
        fjs = FlexibleJobShop(configuration, jobs)
        fjs.run()
        self.assertEqual(fjs.solver.ObjectiveValue() / 6, 229.0)
        jobs_starts = sorted([(k[0], val.start) for k, val in fjs.solution.items()], key=lambda x: x[1])
        self.assertEqual(jobs_starts[0], (3, 9))

    def test_priority_capacity_two(self):
        jobs = {
            'jobs':[
            {"tasks": [('GF', 14)], "priority": 2},  # 4
            {"tasks": [('GF', 13)], "priority": 2},  # 2-3
            {"tasks": [('GF', 15)], "priority": 2},  # 2-3
            {"tasks": [('GF', 17)], "priority": 3}   # Goes first
        ]}
        configuration = deepcopy(self.configuration)
        configuration.update({
            'capacity': {'GF': 2}
        })
        fjs = FlexibleJobShop(configuration, jobs)
        fjs.run()
        self.assertEqual(fjs.solver.ObjectiveValue() / 6, 88.0)

    def test_capacity_one(self):
        configuration = deepcopy(self.configuration)
        configuration.update({
            'capacity': {'GF': 1},
            'tick': 1
        })

        fjs = FlexibleJobShop(configuration, self.jobs)
        fjs.run()
        self.assertEqual(fjs.solver.ObjectiveValue(), 229.0)

    def test_convert_solution(self):
        solution = {
            (0, 0): AssignedTaskType(machine='GF', start=41, duration=46, end=87, metadata=None),
            (1, 0): AssignedTaskType(machine='GF', start=185, duration=44, end=229, metadata=None),
            (2, 0): AssignedTaskType(machine='GF', start=9, duration=32, end=41, metadata=None),
            (3, 0): AssignedTaskType(machine='GF', start=87, duration=98, end=185, metadata=None)
        }
        output = convert_solution(self.configuration['resource_calendar_start'], solution)
        self.assertDictEqual(output, {
            '(0, 0)': {'start_date': '2020-04-07 17:00:00', 'end_date': '2020-04-09 15:00:00'},
            '(1, 0)': {'start_date': '2020-04-13 17:00:00', 'end_date': '2020-04-15 13:00:00'},
            '(2, 0)': {'start_date': '2020-04-06 09:00:00', 'end_date': '2020-04-07 17:00:00'},
            '(3, 0)': {'start_date': '2020-04-09 15:00:00', 'end_date': '2020-04-13 17:00:00'}
        })

    def test_multiple_tasks(self):
        self.configuration.update({
            'capacity': {'GF': 1, 'BV': 1}
        })
        jobs = {
            'jobs':[
            {"tasks": [('GF', 14), ('BV', 18)], "priority": 1},
            {"tasks": [('GF', 15), ('BV', 20)], "priority": 1},
        ]}
        fjs = FlexibleJobShop(self.configuration, jobs)
        fjs.run()
        self.assertEqual(fjs.solver.ObjectiveValue() / 6, 105.0)

    def test_multiple_tasks_with_capacity(self):
        self.configuration.update({
            'capacity': {'GF': 2, 'BV': 1}
        })
        jobs = {
            'jobs':[
            {"tasks": [('GF', 14), ('BV', 18)], "priority": 1},
            {"tasks": [('GF', 15), ('BV', 20)], "priority": 1},
        ]}
        fjs = FlexibleJobShop(self.configuration, jobs)
        fjs.run()
        self.assertEqual(fjs.solver.ObjectiveValue() / 6, 78.0)

    def test_multiple_tasks_with_priority(self):
        self.configuration.update({
            'capacity': {'GF': 1, 'BV': 1}
        })
        jobs = {
            'jobs':[
            {"tasks": [('GF', 14), ('BV', 18)], "priority": 1},
            {"tasks": [('GF', 15), ('BV', 20)], "priority": 2},
        ]}
        fjs = FlexibleJobShop(self.configuration, jobs)
        fjs.run()
        self.assertEqual(fjs.solver.ObjectiveValue() / 6, 105.0)

    def test_already_running_task(self):
        self.configuration.update({
            'capacity': {'GF': 1, 'BV': 1}
        })
        jobs = {
            'jobs':[
            {"tasks": [('GF', 14), ('BV', 18)], "priority": 1, "running": {"time_left": 4}},
            {"tasks": [('GF', 15), ('BV', 20)], "priority": 2},
        ]}
        fjs = FlexibleJobShop(self.configuration, jobs)
        fjs.run()
        self.assertEqual(fjs.solver.ObjectiveValue() / 6, 80.0)
        jobs_starts = sorted([(k, val.start) for k, val in fjs.solution.items()], key=lambda x: x[1])
        # First job, task is that running one
        self.assertEqual(jobs_starts[0][0], (0, 0))

    def test_tasks_by_resource(self):
        fjs = FlexibleJobShop(self.configuration, self.jobs)
        fjs.run()
        gf_tasks = get_solution_by_resource(fjs.solution, 'GF')
        self.assertListEqual(gf_tasks, [
            (0, 0, AssignedTaskType(machine='GF', start=9, duration=31, end=40, metadata=None)),
            (1, 0, AssignedTaskType(machine='GF', start=9, duration=30, end=39, metadata=None)),
            (3, 0, AssignedTaskType(machine='GF', start=39, duration=49, end=88, metadata=None)),
            (2, 0, AssignedTaskType(machine='GF', start=40, duration=47, end=87, metadata=None))
        ])

    def test_tick(self):
        configuration = deepcopy(self.configuration)
        configuration.update({
            'tick': 3,
            'capacity': {}
        })
        jobs = {
            'jobs':[
            {"tasks": [('GF', 1.3)], "priority": 1},
            # 1h30m will be converted to 1h40m due to the tick being 20 minutes
            {"tasks": [('GF', 1.5)], "priority": 1}
        ]}
        fjs = FlexibleJobShop(configuration, jobs)
        fjs.run()
        self.assertAlmostEqual(fjs.solver.ObjectiveValue() / 3, 12.0)
        solution = convert_solution(configuration['resource_calendar_start'], fjs.solution)
        self.assertDictEqual(solution,
                             {'(0, 0)': {'start_date': '2020-04-06 09:00:00',
                                'end_date': '2020-04-06 10:20:00'},
                             '(1, 0)': {'start_date': '2020-04-06 10:20:00',
                                'end_date': '2020-04-06 12:00:00'}})

    def test_bad_tick_configuration(self):
        configuration = deepcopy(self.configuration)
        configuration.update({
            'tick': 8
        })
        with self.assertRaises(InvalidConfiguration):
            fjs = FlexibleJobShop(configuration, self.jobs)

    def test_jobs_resource_calendar_start(self):
        jobs = deepcopy(self.jobs)
        jobs.update({
            'resource_calendar_start': datetime(2020, 5, 5)
        })
        fjs = FlexibleJobShop(self.configuration, jobs)
        fjs.run()
        solution = convert_solution(jobs['resource_calendar_start'], fjs.solution)
        self.assertEqual(solution, {
            '(0, 0)': {
                'start_date': '2020-05-06 17:00:00',
                'end_date': '2020-05-08 15:00:00'
            },
            '(1, 0)': {
                'start_date': '2020-05-05 09:00:00',
                'end_date': '2020-05-06 15:00:00'
            },
            '(2, 0)': {
                'start_date': '2020-05-05 09:00:00',
                'end_date': '2020-05-06 17:00:00'
            },
            '(3, 0)': {
                'start_date': '2020-05-06 15:00:00',
                'end_date': '2020-05-08 16:00:00'
            }
        })

    def test_metadata(self):
        jobs = {
            'jobs': [
                {"tasks": [('GF', 14)], "priority": 1, "metadata": {'source_id': 27}},
                {"tasks": [('GF', 13)], "priority": 1}
            ]
        }

        fjs = FlexibleJobShop(self.configuration, jobs)
        fjs.run()
        solution = convert_solution(self.configuration['resource_calendar_start'], fjs.solution)
        self.assertDictEqual(solution, {
            '(0, 0)': {
                'start_date': '2020-04-06 09:00:00',
                'end_date': '2020-04-07 16:00:00',
                'metadata': {'source_id': 27}
            },
            '(1, 0)': {
                'start_date': '2020-04-06 09:00:00',
                'end_date': '2020-04-07 15:00:00'
            }
        })
