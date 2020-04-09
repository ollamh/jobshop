from unittest import TestCase

from common.plotter import Plotter

from jobshop_machine_calendar_v1 import flexible_jobshop, AssignedTaskType


class MachineCalendarTest(TestCase):

    def test_single_capacity_one_job(self):
        result, plotter_result = flexible_jobshop(capacity={'GF': 1}, jobs=[[('GF', 12), ('GF', 13)]], ranges=[(0, 11), (15, 30)])
        self.assertDictEqual(result, {
            (0, 0): AssignedTaskType(machine='GF', start=0, duration=16, end=16),
            (0, 1): AssignedTaskType(machine='GF', start=16, duration=13, end=29)
        })

    def test_single_capacity_multi_job(self):
        result, plotter_result = flexible_jobshop(capacity={'GF': 1}, jobs=[[('GF', 12)], [('GF', 13)]], ranges=[(0, 11), (15, 30)])
        self.assertDictEqual(result, {
            (0, 0): AssignedTaskType(machine='GF', start=0, duration=16, end=16),
            (1, 0): AssignedTaskType(machine='GF', start=16, duration=13, end=29)
        })

    def test_no_split(self):
        jobs = [[(0, 20), (0, 15)]]
        ranges = [(0, 48)]

        result, plotter_result = flexible_jobshop(jobs=jobs, ranges=ranges)
        self.assertDictEqual(result, {
            (0, 0): AssignedTaskType(machine=0, start=0, duration=20, end=20),
            (0, 1): AssignedTaskType(machine=0, start=20, duration=15, end=35)
        })

    def test_no_solution(self):
        jobs = [[(0, 100)]]
        ranges = [(0, 30), (40, 60)]

        result, plotter_result = flexible_jobshop(jobs=jobs, ranges=ranges)
        self.assertIsNone(result)

    def test_capacity_two(self):
        jobs = [[('GF', 14)], [('GF', 13)], [('GF', 15)], [('GF', 17)]]
        capacity = {'GF': 2}
        ranges = [(0, 20), (30, 40), (50, 70)]
        result, plotter_result = flexible_jobshop(jobs=jobs, ranges=ranges, capacity=capacity)
        self.assertDictEqual(result, {
            (0, 0): AssignedTaskType(machine='GF', start=0, duration=14, end=14),
            (1, 0): AssignedTaskType(machine='GF', start=0, duration=13, end=13),
            (2, 0): AssignedTaskType(machine='GF', start=14, duration=25, end=39),
            (3, 0): AssignedTaskType(machine='GF', start=13, duration=27, end=40)
        })

    def test_multiple_resources(self):
        jobs = [[('GF', 14), ('BN', 20)], [('GF', 13), ('BN', 15)], [('GF', 15), ('BN', 10)],
                        [('GF', 17), ('BN', 5)]]
        capacity = {'GF': 2, 'BN': 1}
        ranges = [(0, 20), (30, 40), (50, 100)]
        result, plotter_result = flexible_jobshop(jobs=jobs, ranges=ranges, capacity=capacity)
        self.assertDictEqual(result, {
            (0, 0): AssignedTaskType(machine='GF', start=0, duration=14, end=14),
            (0, 1): AssignedTaskType(machine='BN', start=38, duration=30, end=68),
            (1, 0): AssignedTaskType(machine='GF', start=0, duration=13, end=13),
             (1, 1): AssignedTaskType(machine='BN', start=13, duration=25, end=38),
             (2, 0): AssignedTaskType(machine='GF', start=13, duration=25, end=38),
             (2, 1): AssignedTaskType(machine='BN', start=68, duration=10, end=78),
             (3, 0): AssignedTaskType(machine='GF', start=14, duration=37, end=51),
             (3, 1): AssignedTaskType(machine='BN', start=78, duration=5, end=83)
        })

    def test_warmups_shutdowns(self):
        jobs = [[('GF', 14)], [('GF', 13)], [('GF', 15)], [('GF', 17)]]
        capacity = {'GF': 2}
        ranges = [(0, 20), (30, 40), (50, 70)]
        warmups = {'GF': 1, 'BN': 2}
        shutdowns = {'GF': 0, 'BN': 1}
        result, plotter_result = flexible_jobshop(jobs=jobs, ranges=ranges, capacity=capacity, warmups=warmups, shutdowns=shutdowns)
        self.assertDictEqual(result, {
            (0, 0): AssignedTaskType(machine='GF', start=0, duration=15, end=15),   # warmup +1 per task
            (1, 0): AssignedTaskType(machine='GF', start=0, duration=14, end=14),
            (2, 0): AssignedTaskType(machine='GF', start=15, duration=37, end=52),  # warmup +2 on two ranges
            (3, 0): AssignedTaskType(machine='GF', start=14, duration=39, end=53)
        })

    def test_priority(self):
        jobs = [
            {"tasks": [('GF', 14)], "priority": 3}, # First
            {"tasks": [('GF', 13)], "priority": 2}, # Two - three
            {"tasks": [('GF', 15)], "priority": 2}, # Two - three
            {"tasks": [('GF', 17)], "priority": 1}  # Four
        ]
        capacity = {'GF': 2}
        ranges = [
            (9, 13),
            (14, 18),
            (33, 37),
            (38, 42),
            (57, 61),
            (62, 66),
            (81, 85),
            (86, 90),
            (105, 109),
            (110, 113),
            (177, 181),
            (182, 186),
            (201, 205),
            (206, 210),
            (225, 229),
            (230, 234)
        ]
        warmups = {'GF': 0, 'BN': 0}
        shutdowns = {'GF': 0, 'BN': 0}
        result, plotter_result = flexible_jobshop(jobs=jobs, ranges=ranges, capacity=capacity, warmups=warmups,
                                                  shutdowns=shutdowns)
        import pudb;pudb.set_trace()
        plotter = Plotter(plotter_result)
        plotter.plot()
        """
        {(0, 0): AssignedTaskType(machine='GF', start=39, duration=45, end=84),
         (1, 0): AssignedTaskType(machine='GF', start=9, duration=30, end=39),
         (2, 0): AssignedTaskType(machine='GF', start=9, duration=32, end=41),
         (3, 0): AssignedTaskType(machine='GF', start=41, duration=49, end=90)}
        """
        self.assertDictEqual(result, {
            (0, 0): AssignedTaskType(machine='GF', start=17, duration=14, end=31),
            (1, 0): AssignedTaskType(machine='GF', start=1, duration=13, end=14),
            (2, 0): AssignedTaskType(machine='GF', start=14, duration=15, end=29),
            (3, 0): AssignedTaskType(machine='GF', start=0, duration=17, end=17)
        })

    def test_new_code(self):
        jobs = [
            {"tasks": [('GF', 14)], "priority": 1},
            {"tasks": [('GF', 13)], "priority": 1},
            {"tasks": [('GF', 15)], "priority": 1},
            {"tasks": [('GF', 17)], "priority": 1}
        ]
        ranges = [(9, 13),
              (14, 18),
              (33, 37),
              (38, 42),
              (57, 61),
              (62, 66),
              (81, 85),
              (86, 90),
              (105, 109),
              (110, 113),
              (177, 181),
              (182, 186)]
        capacity = {'GF': 1}
        warmups = {'GF': 0, 'BN': 0}
        shutdowns = {'GF': 0, 'BN': 0}
        result, plotter_result = flexible_jobshop(jobs=jobs, ranges=ranges, capacity=capacity, warmups=warmups,
                                                  shutdowns=shutdowns)

        # [!] multiple solutions available - works 50% of the time
        self.assertDictEqual(result, {
            (0, 0): AssignedTaskType(machine='GF', start=41, duration=46, end=87),
            (1, 0): AssignedTaskType(machine='GF', start=9, duration=30, end=39),
            (2, 0): AssignedTaskType(machine='GF', start=9, duration=32, end=41),
            (3, 0): AssignedTaskType(machine='GF', start=39, duration=49, end=88)
        })

        # with priority 3-2-2-1
        # self.assertDictEqual(result, {
        #     (0, 0): AssignedTaskType(machine='GF', start=15, duration=31, end=46),
        #     (1, 0): AssignedTaskType(machine='GF', start=66, duration=94, end=160),
        #     (2, 0): AssignedTaskType(machine='GF', start=16, duration=32, end=48),
        #     (3, 0): AssignedTaskType(machine='GF', start=46, duration=49, end=95)
        # })
