#!/usr/bin/python
# -*- coding: utf-8 -*-

# python imports
import math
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

FixedTaskType = collections.namedtuple('FixedTaskType', 'id job task machine start end')
TaskType = collections.namedtuple('TaskType', 'start end interval')
AssignedTaskType = collections.namedtuple('AssignedTaskType', 'machine start duration end metadata')
TaskSolution = collections.namedtuple('TaskSolution', 'task_id, start_value, selected, machine, duration')


CONFIGURATION = {
    'resources': ['GF', 'BN', 'BV'],
    'capacity': {'GF': 1},
    'warmups': {'GF': 0, 'BN': 0},
    'shutdowns': {'GF': 0, 'BN': 0}
}


class InvalidConfiguration(BaseException):
    pass


class Context:

    def __init__(self):
        self.__context = collections.defaultdict(dict)

    def __getitem__(self, item):
        return self.__context.__getitem__(item)

    def __getattr__(self, item):
        return self.__context.__getitem__(item)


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
            ResourceCalendarPlugin,
            PriorityPlugin,
            CapacityPlugin
        ]

        self.validate_configuration(configuration)

        self.ctx = Context()
        self.ctx.configuration = deepcopy(configuration)
        self.ctx.jobs = deepcopy(jobs['jobs'])
        self.ctx.fixed_tasks = collections.defaultdict(list)
        # Check fixed tasks id uniquity
        fixed_tasks_ids = [i[0] for i in jobs.get('fixed_tasks', [])]
        if len(fixed_tasks_ids) != len(set(fixed_tasks_ids)):
            raise InvalidConfiguration('Fixed tasks ids are not unique')
        for i in deepcopy(jobs.get('fixed_tasks', [])):
            task = FixedTaskType(*i)
            self.ctx.fixed_tasks[task.machine].append(task)
        self.ctx.resource_calendar_start = jobs.get('resource_calendar_start')
        self.ctx.resources = self.ctx.configuration['resources']

        self.ctx.model = cp_model.CpModel()
        self.solver = cp_model.CpSolver()
        self.status = None
        self.plotter_solution = None
        self.solution = None

        # Plugin init
        for plugin_class in self.plugin_classes:
            self.plugins.append(plugin_class(self.ctx, *args, **kwargs))

    @staticmethod
    def validate_configuration(configuration):
        # Tick has to be integer portion of an hour
        tick = configuration.get('tick') or 6
        if 60 // tick != math.ceil(60 / tick):
            raise InvalidConfiguration(f'Tick {tick} is not a divisor of an hour')

    def __run_on_plugins(self, method, *args, **kwargs):
        results = {}
        for plugin in self.plugins:
            func = getattr(plugin, method, False)
            if func:
                results[plugin.__module__] = func(*args, **kwargs)
        return results

    def run(self):
        self.__run_on_plugins('prepare_data', self.ctx)
        self.__run_on_plugins('apply_constraints', self.ctx)
        self.set_objective()
        self.run_solver()
        self.prepare_output()

    def set_objective(self):
        # Makespan objective
        # TODO: May be a different objective, let's consider it as another mixin method
        makespan = self.ctx.model.NewIntVar(0, self.ctx.horizon, 'makespan')
        # self.ctx.model.AddMaxEquality(makespan, self.ctx.job_ends)
        # self.ctx.model.AddMaxEquality(makespan, list(self.ctx.starts.values()))
        self.ctx.model.AddMaxEquality(makespan, self.ctx.job_ends)
        self.ctx.model.Minimize(makespan)
        # TODO: Check possible ways to define the order in which we take intervals,
        # TODO: choosing first the previous tasks in the task sequence, thus
        # TODO: making them more important than the others
        # intervals = []
        # for i in self.ctx.intervals_per_resources.values():
        #     intervals.extend(i)
        # self.ctx.model.AddDecisionStrategy(intervals, cp_model.CHOOSE_FIRST, cp_model.SELECT_MIN_VALUE)
        # .....

    def run_solver(self):
        # solver.parameters.search_branching = cp_model.FIXED_SEARCH
        # TODO: Add parameters as a part of an input
        self.solver.parameters.num_search_workers = 2
        self.solver.parameters.max_time_in_seconds = 60
        solution_printer = SolutionPrinter()
        self.status = self.solver.SolveWithSolutionCallback(self.ctx.model, solution_printer)

        if self.status not in [cp_model.OPTIMAL, cp_model.FEASIBLE]:
            _logger.error(f'{self.solver.ResponseStats()}')
            return False
        return True

    def prepare_output(self):
        # solver result to solution object
        if self.status not in [cp_model.OPTIMAL, cp_model.FEASIBLE]:
            return

        solver = self.solver
        starts = self.ctx.starts
        presences = self.ctx.presences
        machine_presences = self.ctx.machine_presences
        durations = self.ctx.durations
        status = self.status

        solution = {}
        plotter_solution = Solution()

        for job_id, job in enumerate(self.ctx.jobs):
            for task_id in range(len(self.ctx.jobs[job_id]['tasks'])):
                start_value = solver.Value(starts[(job_id, task_id)])
                machine = -1
                duration = -1
                selected = -1

                for _, _, alt_id in filter(lambda presence: (presence[0], presence[1]) == (job_id, task_id), presences.keys()):
                    if solver.Value(presences[(job_id, task_id, alt_id)]):
                        _logger.info(f"For job {job_id}, task {task_id} the alternative {alt_id} was selected")
                        machine = machine_presences[(job_id, task_id, alt_id, presences[(job_id, task_id, alt_id)])]
                        # [TODO]: check why intervals per resources is list
                        # interval = intervals_per_resources[(machine, job_id, task_id, alt_id)][0]
                        duration = durations[(job_id, task_id, alt_id, presences[(job_id, task_id, alt_id)])]
                        end = start_value + duration
                        selected = alt_id
                        solution[job['index'], task_id] = AssignedTaskType(
                            machine=machine,
                            start=start_value / self.ctx.tick,
                            duration=duration / self.ctx.tick,
                            end=end / self.ctx.tick,
                            metadata=self.ctx.jobs[job_id].get('metadata', None)
                        )
                        plotter_solution.append(
                            job['index'],
                            job.get('priority') or 1,
                            TaskSolution(task_id, start_value, selected, machine, duration)
                        )

        for resource, fixed_tasks_periods in self.ctx.breaks_periods.items():
            fixed_tasks_per_resource = self.ctx.fixed_tasks[resource]
            for period_id, period_start, period_end in fixed_tasks_periods:
                try:
                    original_task = list(filter(lambda x: x.id == period_id, fixed_tasks_per_resource))[0]
                except KeyError:
                    _logger.error(
                        f"Bad period id found {period_id}, which is supposed to be in the {fixed_tasks_per_resource}. Skipping it.")
                    continue
                else:
                    solution[period_id, 0] = AssignedTaskType(
                        machine=resource,
                        start=period_start / self.ctx.tick,
                        duration=(period_end - period_start) / self.ctx.tick,
                        end=period_end / self.ctx.tick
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
