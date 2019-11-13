from unittest import TestCase

from datetime import datetime

from common.solvers.flexible_job_shop import FlexibleJobShop
from common.utils import get_breaks, get_resource_schedule


class FlexibleJobShopTestCase(TestCase):

    @staticmethod
    def find_number_of_tasks_in_solution(solution, start_value=0, duration=0, machine=None):
        number = 0
        for tasks in solution.values():
            for task in tasks:
                if task.start_value == start_value and task.duration == duration and task.machine == machine:
                    number += 1
        return number

    def setUp(self) -> None:
        # , [(432, 'SP')]  , [(216, 'SP')]   , [(144, 'SP')]
        self.jobs = {
            'job0': [[(216, 'G')], [(18, 'BN')], [(9, 'T1')], [(4, 'T2')], [(6, 'PK')]],
            'job1': [[(216, 'G')], [(8, 'BV')], [(9, 'T2')], [(2, 'PK')]],
            'job2': [[(216, 'G')], [(9, 'BN')], [(9, 'T2')], [(3, 'T1')], [(2, 'PK')]]
        }

    def test_solve_capacity_2(self):
        self.capacity = {
            'G': 2
        }
        self.solver = FlexibleJobShop(jobs=self.jobs, capacity=self.capacity)
        solution = self.solver.solve()
        self.assertEqual(set(solution.keys()), set(['job0', 'job1', 'job2']))
        # Check that we have two tasks assigned to the same machine in the same period
        self.assertEqual(self.find_number_of_tasks_in_solution(solution, start_value=0, duration=216, machine='G'), 2)
        # self.solver.plot_solution()

    def test_solve_machine_calendar(self):
        self.jobs = {
            'job0': [[(216, 'G')], [(18, 'BN')], [(9, 'T1')], [(4, 'T2')], [(6, 'PK')]],
            'job1': [[(216, 'G')], [(8, 'BV')], [(9, 'T2')], [(2, 'PK')]],
            'job2': [[(216, 'G')], [(9, 'BN')], [(9, 'T2')], [(3, 'T1')], [(2, 'PK')]]
        }
        self.capacity = {
            'G': 2
        }
        self.machine_calendar = {
            'G': {
                '0': [(9, 13), (14, 18)],  # Mon
                '1': [(9, 13), (14, 18)],  # Tue
                '2': [(9, 13), (14, 18)],  # Wed
                '3': [(9, 13), (14, 18)],  # Thu
                '4': [(9, 13), (14, 17)],  # Fri
            }
        }
        breaks = {}
        for resource, schedule in self.machine_calendar.items():
            breaks[resource] = get_breaks(schedule)
        self.solver = FlexibleJobShop(
            jobs=self.jobs, capacity=self.capacity, resource_breaks=breaks)
        self.solver.plot_solution()
