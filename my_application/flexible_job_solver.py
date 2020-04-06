#!/usr/bin/python
# -*- coding: utf-8 -*-

# python imports
from datetime import datetime
from ortools.sat.python import cp_model
from sortedcontainers import SortedList
import collections

# local imports
from common.printer import SolutionPrinter
from common.solvers.flexible_job_shop import Solution
from common.plotter import Plotter
from common import utils

# plugin system
from my_application.plugins.capacity import Plugin as CapacityPlugin
from my_application.plugins.resource_calendar import Plugin as ResourceCalendarPlugin
from my_application.plugins.priority import Plugin as PriorityPlugin

# dev
import logging
_logger = logging.getLogger(__name__)

TaskType = collections.namedtuple('TaskType', 'start end interval')
AssignedTaskType = collections.namedtuple('AssignedTaskType', 'machine start duration end')
TaskSolution = collections.namedtuple('TaskSolution', 'task_id, start_value, selected, machine, duration')


CONFIGURATION = {
    'resources': ['GF', 'BN', 'BV'],
    'capacity': {'GF': 1},
    'warmups': {'GF': 0, 'BN': 0},
    'shutdowns': {'GF': 0, 'BN': 0}
}


class FlexibleJobShop(ResourceCalendarPlugin, CapacityPlugin, PriorityPlugin):

    tick = 60  # in minutes TODO: Set to 10 minutes after test ends

    def __init__(self, configuration, jobs, *args, **kwargs):
        self.configuration = configuration.copy()
        self.jobs = jobs
        self.resources = self.configuration['resources']
        self.horizon = self._find_horizon()
        self.model = cp_model.CpModel()
        self.solver = cp_model.CpSolver()
        self.status = None
        super(FlexibleJobShop, self).__init__(configuration, jobs, *args, **kwargs)
        # self._durations = {}
        # self._job_ends = []
        # self._machine_presences = {}
        # self._presences = {}
        # self._solution = {}
        # self._solver = None
        # self._starts = {}
        # self._status = None
        # 
        # self._abs_start_date = datetime.now()
        # self._horizon = self._find_horizon()
        # self._model = cp_model.CpModel()
        # self._num_jobs = len(jobs)
        # self._all_jobs = range(self._num_jobs)


    # ########## main methods ##########

    def prepare_data(self):
        super(FlexibleJobShop, self).prepare_data()

    def apply_constraints(self):
        super(FlexibleJobShop, self).apply_constraints()

    def set_objective(self):
        # Makespan objective
        # TODO: May be a different objective, let's consider it as another mixin method
        makespan = self.model.NewIntVar(0, self.horizon, 'makespan')
        self.model.AddMaxEquality(makespan, self.job_ends)
        self.model.Minimize(makespan)
        # .....

    def run_solver(self):
        # solver.parameters.search_branching = cp_model.FIXED_SEARCH
        # TODO: Add parameters as a part of an input
        self.solver.parameters.num_search_workers = 2
        self.solver.parameters.max_time_in_seconds = 60
        solution_printer = SolutionPrinter()
        self.status = self.solver.SolveWithSolutionCallback(self.model, solution_printer)

        if self.status not in [cp_model.OPTIMAL, cp_model.FEASIBLE]:
            _logger.error(f'{self.solver.ResponseStats()}')
            return False
        return True

    def prepare_output(self):
        # solver result to solution object

        solver = self.solver
        starts = self.starts
        presences = self.presences
        machine_presences = self.machine_presences
        durations = self.durations
        status = self.status

        solution = {}
        plotter_solution = Solution()

        for job_id, job in enumerate(self.jobs):
            for task_id in range(len(self.jobs[job_id]['tasks'])):
                start_value = solver.Value(starts[(job_id, task_id)])
                machine = -1
                duration = -1
                selected = -1

                for _, _, alt_id in filter(lambda presence: (presence[0], presence[1]) == (job_id, task_id), presences.keys()):
                    if solver.Value(presences[(job_id, task_id, alt_id)]):
                        machine = machine_presences[(job_id, task_id, alt_id, presences[(job_id, task_id, alt_id)])]
                        # [TODO]: check why intervals per resources is list
                        # interval = intervals_per_resources[(machine, job_id, task_id, alt_id)][0]
                        duration = durations[(job_id, task_id, alt_id, presences[(job_id, task_id, alt_id)])]
                        end = start_value + duration
                        selected = alt_id
                        solution[job_id, task_id] = AssignedTaskType(
                            machine=machine,
                            start=start_value,
                            duration=duration,
                            end=end
                        )
                        plotter_solution.append(
                            job_id,
                            TaskSolution(task_id, start_value, selected, machine, duration)
                        )

        print('Solve status: %s' % solver.StatusName(status))
        print('Optimal objective value: %i' % solver.ObjectiveValue())
        print('Statistics')
        print('  - conflicts : %i' % solver.NumConflicts())
        print('  - branches  : %i' % solver.NumBranches())
        print('  - wall time : %f s' % solver.WallTime())

        self.solution = solution
        self.plotter_solution = plotter_solution


    def print_plotter(self):
        # solution object to plotter object, then plot

        if not self._plotter_solution:
            return False

        plotter = Plotter(self._plotter_solution)
        plotter.plot()


    # ########## under-the-hood methods ##########

    def _find_horizon(self):
        # get final time as jobs are run in series
        horizon = 0

        for job in self.jobs:
            max_task_duration = 0
            for (resource, task_duration) in job['tasks']:
                max_task_duration = max(max_task_duration, task_duration)
            horizon += max_task_duration

        return horizon

#
# if __name__ == "__main__":
#     # execute only if run as a script
#
#     # jobs = {
#     #     'job0': [[(216, 'G')], [(18, 'BN')], [(9, 'T1')], [(4, 'T2')], [(6, 'PK')]],
#     #     'job1': [[(216, 'G')], [(8, 'BV')], [(9, 'T2')], [(2, 'PK')]],
#     #     'job2': [[(216, 'G')], [(9, 'BN')], [(9, 'T2')], [(3, 'T1')], [(2, 'PK')]]
#     # }
#
#     fjs = FlexibleJobShop(CONFIGURATION, [
#             {"tasks": [('GF', 14)], "priority": 3},
#             {"tasks": [('GF', 13)], "priority": 2},
#             {"tasks": [('GF', 15)], "priority": 2},
#             {"tasks": [('GF', 17)], "priority": 1}
#         ])
#
#     fjs.prepare_data()
#     fjs.apply_constraints()
#
#     # fjs.run_solver()
#     # fjs.prepare_output()
#     # fjs.print_plotter()
