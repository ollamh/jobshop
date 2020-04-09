import collections
from datetime import datetime
from typing import Dict
from ortools.sat.python import cp_model
from sortedcontainers import SortedList

from common.printer import SolutionPrinter
from common.plotter import Plotter
from common.utils import get_resource_schedule

import logging
logger = logging.getLogger(__name__)


TaskSolution = collections.namedtuple('TaskSolution', 'task_id, start_value, selected, machine, duration')
Task = collections.namedtuple('Task', 'start end interval')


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
    """
    Class which encapsulates logic of resolving flexible job shop problem
    Input data:
        jobs: {
            'job0': [[(216, 'G')], [(18, 'BN')], (9, 'T1'), (4, 'T2'), (6, 'PK'), (432, 'SP')],
            'job1': [(216, 'G'), (8, 'BV'), (9, 'T2'), (2, 'PK'), (216, 'SP')],
            'job3': [(216, 'G'), (9, 'BN'), (9, 'T2'), (3, 'T1'), (2, 'PK'), (144, 'SP')]
        }

        capacity: {
            'G': 2,
            'SP': 999
        }
    """

    def __init__(self, jobs: Dict, capacity: Dict, resource_calendar: Dict = None, horizon=None, start_date=None) -> None:
        """
        :param jobs: Dict of jobs to plan, each containing list of tasks in the production order
        :param capacity: Dict containing number of alternatives for each machine
        :param resource_calendar: Dict containing resources availability information
        :param horizon: The planning depth (usually is calculated based on the maximum of all tasks)
        :param start_date: The planning starting date
        """
        self._solution = None
        self._jobs = jobs
        self._capacity = capacity
        self._horizon = horizon or self._calculate_horizon()
        self._horizon_days = self._horizon // 6 // 24 + 1
        self._start_date = start_date or datetime.now()
        self._resource_calendar = resource_calendar or {}
        self.resource_availability_periods = collections.defaultdict(list)
        self.resource_non_pacing_ranges = collections.defaultdict(dict)
        self.resource_pacing_ranges = collections.defaultdict(dict)
        # Calculate the resource availability based on the calendar and the planner starting date
        for resource in self._resource_calendar.keys():
            self.resource_availability_periods[resource] = get_resource_schedule(
                self._start_date, resource, self._resource_calendar, days=self._horizon_days)
            resource_pacing_ranges, resource_non_pacing_ranges = self._calculate_ranges(
                self.resource_availability_periods[resource]
            )
            self.resource_pacing_ranges[resource] = resource_pacing_ranges
            self.resource_non_pacing_ranges[resource] = resource_non_pacing_ranges
        self._model = cp_model.CpModel()
        self.num_jobs = len(self._jobs)
        self.all_jobs = range(self.num_jobs)
        self.machines = list(set([task[0][1] for job in self._jobs.values() for task in job]))
        # Set default number of alternatives per machine to 1 if no machine is present in this list
        self.alternative_machines = collections.defaultdict(lambda: 1)
        # Update alternatives with known capacity
        self.alternative_machines.update(**self._capacity)
        # Global storage of variables. (machines to intervals)
        self.intervals_per_resources = collections.defaultdict(list)
        # Set resources demand counters
        self.machine_demands = collections.defaultdict(list)
        self.starts = {}  # indexed by (job_id, task_id).
        self.presences = {}  # indexed by (job_id, task_id, alt_id).
        self.job_ends = []

    def _calculate_ranges(self, machine_periods):
        spacing_range = {}
        non_pacing_range = {}
        for range_id, rang in enumerate(machine_periods):
            spacing_range[range_id] = rang[1] - rang[0]
            range_count = range_id
            if range_id == 0:
                previous_range = rang[1]
                non_pacing_range[0] = 0
            else:
                non_pacing_range[range_id] = rang[0] - previous_range
                previous_range = rang[1]
        non_pacing_range[range_id + 1] = 0
        return spacing_range, non_pacing_range

    def _calculate_horizon(self):
        horizon = 0
        for job in self._jobs.values():
            for task in job:
                max_task_duration = 0
                for alternative in task:
                    max_task_duration = max(max_task_duration, alternative[0])
                horizon += max_task_duration
        return horizon

    def _prepare(self):
        # Scan the jobs and create the relevant variables and intervals.
        for job_id, job in self._jobs.items():
            num_tasks = len(job)
            previous_end = None
            for task_id, task in enumerate(job):

                # Get resource id
                resource = task[0][1]

                min_duration = task[0][0]
                max_duration = task[0][0]

                num_alternatives = len(task)
                all_alternatives = range(num_alternatives)
                # Make alternative task durations intervals
                for alt_id in range(1, num_alternatives):
                    alt_duration = task[alt_id][0]
                    min_duration = min(min_duration, alt_duration)
                    max_duration = max(max_duration, alt_duration)

                # Create main interval for the task.
                suffix_name = '_j%s_t%i' % (job_id, task_id)
                # Get the starting value from domain values related to this resource
                start = self._model.NewIntVarFromDomain(
                    cp_model.Domain.FromIntervals(
                        self.resource_availability_periods[resource]), 'start' + suffix_name)
                # This is a start value from whole domain of values
                # start = self._model.NewIntVar(0, self._horizon, 'start' + suffix_name)
                duration = self._model.NewIntVar(min_duration, max_duration,
                                           'duration' + suffix_name)

                # Calculate the duration of a task with respect to a machine availability
                duration_buckets = collections.defaultdict(list)
                range_count = len(self.resource_availability_periods[resource])
                for range_id, rang in enumerate(self.resource_availability_periods[resource]):
                    for i in range(rang[0], rang[1]):
                        sum_pacing = 0
                        if (i + duration) <= rang[1]:
                            duration_buckets[duration].append(i)
                            sum_pacing = 0
                        else:
                            remaining = duration - (rang[1] - i)
                            for j in range((range_id + 1), range_count + 1):
                                if remaining <= self.resource_availability_periods[resource][j][1] - self.resource_availability_periods[resource][j][0]:
                                    for z in range(range_id, j):
                                        sum_pacing = sum_pacing + self.resource_non_pacing_ranges[resource][z + 1]
                                    duration_buckets[duration + sum_pacing].append(i)
                                    break
                                else:
                                    remaining = remaining - (self.resource_availability_periods[resource][j][1] - self.resource_availability_periods[resource][j][0])
                print(duration_buckets)
                max_duration = duration
                for counter, values in duration_buckets.items():
                    if counter > max_duration:
                        max_duration = counter

                end = self._model.NewIntVar(0, self._horizon, 'end' + suffix_name)
                interval = self._model.NewIntervalVar(duration, max_duration, end,
                                                'interval' + suffix_name)

                all_bool_vars = []
                for counter, values in duration_buckets.items():
                    suffix1 = '_%s' % counter
                    bool_var = self._model.NewBoolVar('d' + suffix_name + suffix1)
                    hours = cp_model.Domain.FromValues(values)
                    self._model.AddLinearExpressionInDomain(start, hours).OnlyEnforceIf(bool_var)
                    self._model.Add(duration == counter).OnlyEnforceIf(bool_var)
                    self._model.Add(end == start + duration)
                    all_bool_vars.append(bool_var)

                self._model.Add(sum(all_bool_vars) == 1)
                # all_tasks[job_id, task_id] = Task(
                #     start=start, end=end, interval=interval)
                self.intervals_per_resources[resource].append(interval)

                # Store the start for the solution.
                self.starts[(job_id, task_id)] = start

                # Add precedence with previous task in the same job.
                if previous_end:
                    self._model.Add(start >= previous_end)
                previous_end = end

                # Create alternative intervals (TODO: We do not have alternative machines yet, TBD)
                if num_alternatives > 1:
                    l_presences = []
                    for alt_id in all_alternatives:
                        alt_suffix = '_j%s_t%i_a%i' % (job_id, task_id, alt_id)
                        l_presence = self._model.NewBoolVar('presence' + alt_suffix)
                        l_start = self._model.NewIntVar(0, self._horizon, 'start' + alt_suffix)
                        l_duration = task[alt_id][0]
                        l_end = self._model.NewIntVar(0, self._horizon, 'end' + alt_suffix)
                        # We use OptionalIntervalVar to be able to apply capacity constraints
                        # later, otherwise the solution will be INFEASIBLE
                        l_interval = self._model.NewOptionalIntervalVar(
                            l_start, l_duration, l_end, l_presence,
                            'interval' + alt_suffix)
                        l_machine = task[alt_id][1]
                        l_presences.append(l_presence)

                        # Link the master variables with the local ones.
                        self._model.Add(start == l_start).OnlyEnforceIf(l_presence)
                        self._model.Add(duration == l_duration).OnlyEnforceIf(l_presence)
                        self._model.Add(end == l_end).OnlyEnforceIf(l_presence)

                        # Add the local interval to the right machine.
                        self.intervals_per_resources[task[alt_id][1]].append(l_interval)

                        # Store the presences for the solution.
                        self.presences[(job_id, task_id, alt_id)] = l_presence
                        # Count machine demands
                        self.machine_demands[l_machine].append(1)

                    # Select exactly one presence variable.
                    self._model.Add(sum(l_presences) == 1)
                else:
                    l_machine = task[0][1]
                    # Set interval machine id here
                    self.intervals_per_resources[task[0][1]].append(interval)
                    # Set machine presence for the task
                    self.presences[(job_id, task_id, 0)] = self._model.NewConstant(1)
                    # Count machine demands
                    self.machine_demands[l_machine].append(1)

            self.job_ends.append(previous_end)

            # Create machines constraints.
            # Apply capacity constraints
            for machine_id in self.machines:
                intervals = self.intervals_per_resources[machine_id]
                logger.error(intervals)
                if len(intervals) > self.alternative_machines[machine_id]:
                    machine_demands = self.machine_demands[machine_id]
                    self._model.AddCumulative(intervals, machine_demands, self.alternative_machines[machine_id])

    def _set_objective(self):
        # Makespan objective
        makespan = self._model.NewIntVar(0, self._horizon, 'makespan')
        self._model.AddMaxEquality(makespan, self.job_ends)
        self._model.Minimize(makespan)

    def solve(self):
        self._prepare()
        self._set_objective()
        # Solve model.
        solver = cp_model.CpSolver()
        solution_printer = SolutionPrinter()
        status = solver.SolveWithSolutionCallback(self._model, solution_printer)

        solution = Solution()
        # Print final solution.
        for job_id in self._jobs.keys():
            print('Job %s:' % job_id)
            for task_id in range(len(self._jobs[job_id])):
                start_value = solver.Value(self.starts[(job_id, task_id)])
                machine = -1
                duration = -1
                selected = -1
                for alt_id in range(len(self._jobs[job_id][task_id])):
                    if solver.Value(self.presences[(job_id, task_id, alt_id)]):
                        duration = self._jobs[job_id][task_id][alt_id][0]
                        machine = self._jobs[job_id][task_id][alt_id][1]
                        selected = alt_id
                print(
                    '  task_%s_%i starts at %i (alt %i, machine %s, duration %i)' %
                    (job_id, task_id, start_value, selected, machine, duration))
                solution.append(job_id, TaskSolution(task_id, start_value, selected, machine, duration))

        print('Solve status: %s' % solver.StatusName(status))
        print('Optimal objective value: %i' % solver.ObjectiveValue())
        print('Statistics')
        print('  - conflicts : %i' % solver.NumConflicts())
        print('  - branches  : %i' % solver.NumBranches())
        print('  - wall time : %f s' % solver.WallTime())
        self._solution = solution
        return solution

    def plot_solution(self):
        if self._solution:
            plotter = Plotter(self._solution)
            plotter.plot()
        else:
            logger.info(f"No solution found")
