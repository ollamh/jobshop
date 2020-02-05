from unittest import TestCase

from jobshop_machine_calendar_v1 import flexible_jobshop, AssignedTaskType


class MachineCalendarTest(TestCase):

    def test_default(self):
        result = flexible_jobshop()
        self.assertDictEqual(result, {
            (0, 0): AssignedTaskType(machine='GF', start=0, duration=16, end=16),
            (0, 1): AssignedTaskType(machine='GF', start=16, duration=13, end=29)
        })

    def test_no_split(self):
        jobs = [[(0, 20), (0, 15)]]
        ranges = [(0, 48)]

        result = flexible_jobshop(jobs=jobs, ranges=ranges)
        self.assertDictEqual(result, {
            (0, 0): AssignedTaskType(machine=0, start=0, duration=20, end=20),
            (0, 1): AssignedTaskType(machine=0, start=20, duration=15, end=35)
        })

    def test_no_solution(self):
        jobs = [[(0, 100)]]
        ranges = [(0, 30), (40, 60)]

        result = flexible_jobshop(jobs=jobs, ranges=ranges)
        self.assertIsNone(result)

