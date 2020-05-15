#!/usr/bin/python
# -*- coding: utf-8 -*-

# python imports
from datetime import datetime
from ortools.sat.python import cp_model
from sortedcontainers import SortedList
import collections
from copy import deepcopy

# local imports
from ..common.printer import SolutionPrinter
from ..common.plotter import Plotter
from ..common import utils

# plugin system
from ..plugins.capacity import Plugin as CapacityPlugin
from ..plugins.resource_calendar import Plugin as ResourceCalendarPlugin
from ..plugins.priority import Plugin as PriorityPlugin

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


class Solution:

    def __init__(self):
        self._internal = collections.defaultdict(list)

    def append(self, key, priority, data):
        self._internal[key, priority].append(data)

    def keys(self):
        return self._internal.keys()

    def __str__(self):
        return self._internal.__str__()

    def __getitem__(self, item):
        return self._internal.__getitem__(item)

    def __getattr__(self, item):
        return self._internal.__getitem__(item)

    def values(self):
        return self._internal.values()

    def group_by_resource(self):
        """
        Return tasks grouped by resource and ordered by start time
        :return:
        """
        resources = collections.defaultdict(SortedList)
        for job_id, job in self._internal.items():
            for task in job:
                resources[task.machine].add((task.start_value, task.duration, job_id, task.task_id))
        return resources


class FlexibleJobShop:

    def __init__(self, configuration, jobs, *args, **kwargs):
        self.plugins = []
        self.plugin_classes = [
            PriorityPlugin,
            CapacityPlugin,
            ResourceCalendarPlugin
        ]

        self.configuration = deepcopy(configuration)
        self.jobs_original = deepcopy(jobs)
        self.jobs = None
        self.resources = self.configuration['resources']
        self.horizon_per_resource = self._find_horizon_per_resource()
        self.model = cp_model.CpModel()
        self.solver = cp_model.CpSolver()
        self.status = None
        self.plotter_solution = None
        self.solution = None

        # Plugin init
        for plugin_class in self.plugin_classes:
            self.plugins.append(plugin_class(configuration, jobs, *args, **kwargs))

    def prepare_jobs(self):
        jobs = deepcopy(self.jobs_original)
        for plugin in self.plugins:
            jobs = plugin.prepare_jobs(jobs)
        self.jobs = jobs

    def prepare_data(self):
        super(FlexibleJobShop, self).prepare_data()

    def apply_constraints(self):
        super(FlexibleJobShop, self).apply_constraints()

    def run(self):
        self.prepare_jobs()
        # self.prepare_data()
        # self.apply_constraints()
        # self.set_objective()
        # self.run_solver()
        # self.prepare_output()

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
        if self.status not in [cp_model.OPTIMAL, cp_model.FEASIBLE]:
            return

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
                        solution[job['index'], task_id] = AssignedTaskType(
                            machine=machine,
                            start=start_value,
                            duration=duration,
                            end=end
                        )
                        plotter_solution.append(
                            job_id,
                            job.get('priority') or 1,
                            TaskSolution(task_id, start_value, selected, machine, duration)
                        )

        _logger.info('Solve status: %s' % solver.StatusName(status))
        _logger.info('Optimal objective value: %i' % solver.ObjectiveValue())
        _logger.info('Statistics')
        _logger.info('  - conflicts : %i' % solver.NumConflicts())
        _logger.info('  - branches  : %i' % solver.NumBranches())
        _logger.info('  - wall time : %f s' % solver.WallTime())

        self.solution = solution
        self.plotter_solution = plotter_solution

    def print_plotter(self):
        # solution object to plotter object, then plot

        if not self.plotter_solution:
            return False

        plotter = Plotter(self.plotter_solution)
        plotter.plot()

    # ########## under-the-hood methods ##########
    def _find_horizon_per_resource(self) -> dict:
        """
        Get total number of hours of work required from the resource.
        This is the first approach for the resource availability calculation
        :return: Dict
        """
        horizon = collections.defaultdict(lambda: 0)

        for job in self.jobs_original:
            hour_counter = 0
            for resource, task_duration in job['tasks']:
                hour_counter += task_duration
                horizon[resource] += hour_counter

        return horizon


class OldFlexibleJobShop(ResourceCalendarPlugin, CapacityPlugin, PriorityPlugin):

    tick = 60  # in minutes TODO: Set to 10 minutes after test ends

    def __init__(self, configuration, jobs, *args, **kwargs):
        self.configuration = configuration.copy()
        self.jobs_original = jobs.copy()
        for i, job in enumerate(self.jobs_original):
            job.update({'index': i})
        self.jobs = sorted(self.jobs_original, key=lambda job: job.get('priority') or 1, reverse=True)
        self.resources = self.configuration['resources']
        self.horizon_per_resource = self._find_horizon_per_resource()
        self.model = cp_model.CpModel()
        self.solver = cp_model.CpSolver()
        self.status = None
        self.plotter_solution = None
        self.solution = None
        super(FlexibleJobShop, self).__init__(configuration, jobs, *args, **kwargs)

    # ########## main methods ##########
    def prepare_data(self):
        super(FlexibleJobShop, self).prepare_data()

    def apply_constraints(self):
        super(FlexibleJobShop, self).apply_constraints()

    def run(self):
        self.prepare_data()
        self.apply_constraints()
        self.set_objective()
        self.run_solver()
        self.prepare_output()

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
        if self.status not in [cp_model.OPTIMAL, cp_model.FEASIBLE]:
            return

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
                        solution[job['index'], task_id] = AssignedTaskType(
                            machine=machine,
                            start=start_value,
                            duration=duration,
                            end=end
                        )
                        plotter_solution.append(
                            job_id,
                            job.get('priority') or 1,
                            TaskSolution(task_id, start_value, selected, machine, duration)
                        )

        _logger.info('Solve status: %s' % solver.StatusName(status))
        _logger.info('Optimal objective value: %i' % solver.ObjectiveValue())
        _logger.info('Statistics')
        _logger.info('  - conflicts : %i' % solver.NumConflicts())
        _logger.info('  - branches  : %i' % solver.NumBranches())
        _logger.info('  - wall time : %f s' % solver.WallTime())

        self.solution = solution
        self.plotter_solution = plotter_solution

    def print_plotter(self):
        # solution object to plotter object, then plot

        if not self.plotter_solution:
            return False

        plotter = Plotter(self.plotter_solution)
        plotter.plot()

    # ########## under-the-hood methods ##########
    def _find_horizon_per_resource(self) -> dict:
        """
        Get total number of hours of work required from the resource.
        This is the first approach for the resource availability calculation
        :return: Dict
        """
        horizon = collections.defaultdict(lambda: 0)

        for job in self.jobs:
            hour_counter = 0
            for resource, task_duration in job['tasks']:
                hour_counter += task_duration
                horizon[resource] += hour_counter

        return horizon
