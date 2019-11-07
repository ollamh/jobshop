from unittest import TestCase

from common.solvers.flexible_job_shop import FlexibleJobShop


class FlexibleJobShopTestCase(TestCase):

    def setUp(self) -> None:
        # , [(432, 'SP')]  , [(216, 'SP')]   , [(144, 'SP')]
        self.jobs = {
            'job0': [[(216, 'G'), (216, 'G')], [(18, 'BN')], [(9, 'T1')], [(4, 'T2')], [(6, 'PK')]],
            'job1': [[(216, 'G'), (216, 'G')], [(8, 'BV')], [(9, 'T2')], [(2, 'PK')]],
            'job2': [[(216, 'G'), (216, 'G')], [(9, 'BN')], [(9, 'T2')], [(3, 'T1')], [(2, 'PK')]]
        }

        self.capacity = {
            'G': 2
        }

        self.solver = FlexibleJobShop(jobs=self.jobs, capacity=self.capacity)

    def test_solve(self):
        solution = self.solver.solve()
        self.solver.plot_solution()
