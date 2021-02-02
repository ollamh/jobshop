import collections
import functools
import math

from typing import Dict
from datetime import datetime, timedelta

from ortools.sat.python import cp_model

from ..common.utils import (
    get_resource_schedule,
    convert_to_datetime,
    is_intersected,
    find_horizon_per_resource
)

from .base import BasePlugin

import logging
_logger = logging.getLogger(__name__)


class Plugin(BasePlugin):

    def __init__(self, ctx, *args, **kwargs):
        self.ctx = ctx
        self._resource_calendar = self.ctx.configuration['resource_calendar']
        self.ctx.tick = self.ctx.configuration.get('tick', 6)
        self._warmups = collections.defaultdict(lambda: 0)
        if self.ctx.configuration.get('warmups'):
            self._warmups.update(self.ctx.configuration['warmups'])
        self._shutdowns = collections.defaultdict(lambda: 0)
        if self.ctx.configuration.get('shutdowns'):
            self._shutdowns.update(self.ctx.configuration['shutdowns'])
        # Take start date from jobs info or from existing configuration or NOW
        self._start_date = convert_to_datetime(
            self.ctx.resource_calendar_start or self.ctx.configuration['resource_calendar_start']
        ) or datetime.now()
        self.start_times = collections.defaultdict(list)
        self.ctx.breaks_periods = collections.defaultdict(dict)
        # Global storage of variables.
        self.ctx.intervals_per_resources = collections.defaultdict(list)
        self.ctx.machine_presences = {}
        self.ctx.durations = {}
        self.ctx.starts = {}  # indexed by (job_id, task_id).
        self.ctx.presences = {}  # indexed by (job_id, task_id, alt_id).
        self.ctx.job_ends = []
        self.ctx.machine_demands = collections.defaultdict(list)
        self.ctx.task_precedences = collections.defaultdict(lambda: collections.defaultdict(list))
        # # TODO: Move to the priority plugin

        self.resource_availability_periods = collections.defaultdict(list)
        self.resource_pacing_ranges = collections.defaultdict(list)
        self.range_count = collections.defaultdict(int)
        self.resource_non_pacing_ranges = collections.defaultdict(list)
        self.duration_buckets = collections.defaultdict(lambda: collections.defaultdict(list))
        self.max_duration = collections.defaultdict(lambda: collections.defaultdict(int))

    def __prepare_calendar(self, jobs):
        self.horizon_per_resource = find_horizon_per_resource(jobs)
        resource_hours = {}
        for resource, resource_calendar in self._resource_calendar.items():
            resource_hours[resource], _ = get_resource_schedule(
                self._start_date, resource, self._resource_calendar,
                tick=self.ctx.tick, hours=self.horizon_per_resource[resource],
                breaks=self.ctx.fixed_tasks[resource]
            )

        try:
            max_hours = max([x[-1][1] for x in resource_hours.values()])
        except:
            max_hours = 0

        for resource in self.horizon_per_resource.keys():
            self.horizon_per_resource[resource] += max_hours

        for resource in self._resource_calendar.keys():
            self.resource_availability_periods[resource], breaks_periods = get_resource_schedule(
                self._start_date, resource, self._resource_calendar,
                tick=self.ctx.tick, hours=self.horizon_per_resource[resource], breaks=self.ctx.fixed_tasks[resource])
            # Task can't start on the last period hour
            self.start_times[resource] = [(i[0], i[1] - 1) for i in self.resource_availability_periods[resource]]
            res = self._calculate_ranges(self.resource_availability_periods[resource], breaks=breaks_periods)
            self.ctx.breaks_periods[resource] = breaks_periods
            self.resource_pacing_ranges[resource] = res['spacing_range']
            self.resource_non_pacing_ranges[resource] = res['non_pacing_range']
            self.range_count[resource] = res['range_count']
        for job in self.ctx.jobs:
            job['tasks'] = [(i[0], math.ceil(i[1] * self.ctx.tick)) for i in job['tasks']]
        # Recalculate horizon using resource calendar or take by default max value from horizon per resource
        self.ctx.horizon = self.calculate_horizon() or max(self.horizon_per_resource.values())

    def calculate_horizon(self) -> int:
        horizon = 0
        for availability_periods in self.resource_availability_periods.values():
            max_resource_horizon = availability_periods[-1][1]
            if max_resource_horizon > horizon:
                horizon = max_resource_horizon
        return horizon

    def prepare_data(self, ctx):
        self.__prepare_calendar(ctx.jobs)
        for job_id, job in enumerate(ctx.jobs):
            _logger.debug(f'Working on the {job_id}')
            for task_id, task in enumerate(job['tasks']):
                self._calculate_duration_buckets(job_id, task_id, task)

    def apply_constraints(self, ctx) -> None:
        for job_id, job in enumerate(ctx.jobs):
            _logger.debug(f'Applying constraints to the {job_id}')
            for task_id, task in enumerate(job['tasks']):
                self._make_constraints(ctx, job_id, task_id, task)
        # self._make_deadlines(ctx)

    def _make_deadlines(self, ctx):
        job_deadlines = {}
        for job_id, job in enumerate(ctx.jobs):
            job_deadlines[job_id] = ctx.model.NewBoolVar(f'job_deadline_{job_id}')
            deadline = 0
            for task_id, task in enumerate(job['tasks']):
                deadline += max(self.duration_buckets[job_id, task_id].keys())
            ctx.model.Add(
                ctx.task_precedences[job_id][len(job['tasks']) - 1][0][1] <= deadline
            ).OnlyEnforceIf(job_deadlines[job_id])
        ctx.model.Add(sum(job_deadlines.values()) >= 80 * len(job_deadlines.keys()) // 100)

    def _make_constraints(self, ctx, job_id, task_id, task) -> None:
        resource, duration_time = task
        # If the resource doesn't have the calendar, we consider
        # all possible values between 0 and horizon minus duration
        start_times = self.start_times[resource] or [(0, ctx.horizon - duration_time)]
        # Create main interval for the task.
        suffix_name = ' job %i task %i MAIN' % (job_id, task_id)
        start = ctx.model.NewIntVarFromDomain(
            cp_model.Domain.FromIntervals(start_times), 'start' + suffix_name)
        duration = ctx.model.NewIntVar(duration_time, self.max_duration[job_id, task_id],
                                   'duration' + suffix_name)
        end = ctx.model.NewIntVar(0, ctx.horizon, 'end' + suffix_name)
        interval = ctx.model.NewIntervalVar(start, duration, end,
                                        'interval' + suffix_name)

        # Store the start for the solution.
        ctx.starts[job_id, task_id] = start

        # Create alternative intervals.
        all_bool_vars = []
        if len(self.duration_buckets[job_id, task_id].items()) > 1:
            # l_duration = alternative task duration
            # values = domain for start times
            # i = enumerate counter of all alternatives
            local_precendences = []
            for i, (l_duration, values) in enumerate(self.duration_buckets[job_id, task_id].items()):
                alt_suffix = ' job %i task %i alternative %i' % (job_id, task_id, l_duration)
                hours = cp_model.Domain.FromValues(values)
                l_start = ctx.model.NewIntVarFromDomain(
                    hours, 'start' + alt_suffix)
                l_duration = l_duration
                l_end = ctx.model.NewIntVar(0, ctx.horizon, 'end' + alt_suffix)

                bool_var = ctx.model.NewBoolVar('d' + alt_suffix)
                l_interval = ctx.model.NewOptionalIntervalVar(
                    l_start, l_duration, l_end, bool_var,
                    'interval' + alt_suffix)
                # TODO: see if we apply not to start but to l_start?? It seems that we have to apply
                # the constraint for start times to the original start times domain, not to the local
                # start times which are already respecting those time constraints
                ctx.model.AddLinearExpressionInDomain(start, hours).OnlyEnforceIf(bool_var)
                # Link the master variables with the local ones.
                ctx.model.Add(duration == l_duration).OnlyEnforceIf(bool_var)
                ctx.model.Add(start == l_start).OnlyEnforceIf(bool_var)
                # TODO: Check whether we have to apply end constraint to global end and not to local end
                # looks like we have to
                ctx.model.Add(end == l_start + l_duration).OnlyEnforceIf(bool_var)
                all_bool_vars.append(bool_var)

                # Add the local interval to the right machine.
                ctx.intervals_per_resources[resource].append(l_interval)
                ctx.machine_presences[job_id, task_id, i, bool_var] = resource
                ctx.durations[job_id, task_id, i, bool_var] = l_duration
                ctx.priorities[resource][ctx.job_priority[job_id]].append((l_start, bool_var))

                # Store the presences for the solution.
                ctx.presences[(job_id, task_id, i)] = bool_var

                ctx.machine_demands[resource].append(bool_var)

                local_precendences.append((l_start, l_end, bool_var))

            # Select exactly one presence variable.
            ctx.model.Add(sum(all_bool_vars) == 1)
            # ctx.task_precedences[job_id][task_id].extend(local_precendences)
            ctx.task_precedences[job_id][task_id].append((start, end, 1))
        else:
            ctx.intervals_per_resources[resource].append(interval)
            ctx.presences[(job_id, task_id, 0)] = 1
            # Last key part is always 1 because this is the only one alternative and it will be
            # chosen by the solver (hopefully)
            ctx.machine_presences[job_id, task_id, 0, 1] = resource
            # We take default task duration from the jobs list
            ctx.durations[job_id, task_id, 0, 1] = ctx.jobs[job_id]['tasks'][task_id][1]
            ctx.priorities[resource][ctx.job_priority[job_id]].append((start, 1))

            ctx.machine_demands[resource].append(1)
            ctx.task_precedences[job_id][task_id].append((start, end, 1))

        ctx.job_ends.append(end)

        # Precedences inside a job.
        try:
            previous_tasks = ctx.task_precedences[job_id][task_id - 1]
            current_tasks = ctx.task_precedences[job_id][task_id]
        except IndexError:
            _logger.debug(f"{job_id}, {task_id} no precedences")
        else:
            for current_task in current_tasks:
                for previous_task in previous_tasks:
                    _logger.info(f"Applying precedence constraint on {current_task[0]} >= {previous_task[1]}")
                    ctx.model.Add(
                        current_task[0] >= previous_task[1]
                    )#.OnlyEnforceIf([previous_task[2], current_task[2]])

    @staticmethod
    def _calculate_ranges(ranges, breaks=None) -> Dict:
        spacing_range = {}
        non_pacing_range = {}
        range_count = 0
        previous_range = 0
        range_id = 0
        for range_id, rang in enumerate(ranges):
            spacing_range[range_id] = rang[1] - rang[0]
            range_count = range_id
            if range_id == 0:
                previous_range = rang[1]
                non_pacing_range[0] = (0, True)
            else:
                # Partial function prepared for a check for intersection between non pacing range
                # and the breaks periods. Example of a functional programming
                is_intersected_partial = functools.partial(is_intersected, (previous_range, rang[0]))
                non_pacing_range[range_id] = (
                    rang[0] - previous_range,
                    # Check if any of the is_intersected check function returns True.
                    # Means that we can't use this non-pacing range as a bridge between
                    # two pacing ranges
                    not any(map(is_intersected_partial, [(br[1], br[2]) for br in breaks]))
                )
                previous_range = rang[1]
        non_pacing_range[range_id + 1] = (0, True)

        return {
            'spacing_range': spacing_range,
            'non_pacing_range': non_pacing_range,
            'range_count': range_count
        }

    # [FIXME] find a way to get "ranges"
    def _calculate_duration_buckets(self, job_id, task_id, task):
        """
        Calculates the duration buckets for a task given resource time table
        :param task: Tuple (resource, number of time chunks for task to process)
        :return: Dictionary of a possible task length depending on the resource timetable
        """
        resource = task[0]
        duration_time = task[1]
        ranges = self.resource_availability_periods[resource]
        non_pacing_ranges = self.resource_non_pacing_ranges[resource]
        range_count = self.range_count[resource]
        for range_id, rang in enumerate(ranges):
            for i in range(rang[0], rang[1]):
                sum_pacing = 0
                if (i + duration_time + self._warmups[resource] + self._shutdowns[resource]) <= rang[1]:
                    self.duration_buckets[job_id, task_id][
                        duration_time + self._warmups[resource] + self._shutdowns[resource]].append(i)
                    sum_pacing = 0
                else:
                    if not non_pacing_ranges[range_id + 1][1]:
                        # If we can't use next pacing range we just stop calculating this bucket, it is unusable
                        break
                    remaining = duration_time + self._warmups[resource] + self._shutdowns[resource] - (rang[1] - i)
                    for j in range((range_id + 1), range_count + 1):
                        non_pacing_check_failed = False
                        if remaining <= ranges[j][1] - ranges[j][0]:
                            for z in range(range_id, j):
                                if not non_pacing_ranges[z + 1][1]:
                                    non_pacing_check_failed = True
                                    break
                                sum_pacing = (sum_pacing + self._shutdowns[resource] + non_pacing_ranges[z + 1][0] +
                                              self._warmups[resource])
                            if not non_pacing_check_failed:
                                self.duration_buckets[job_id, task_id][duration_time + sum_pacing].append(i)
                            break
                        else:
                            remaining = remaining - (ranges[j][1] - ranges[j][0])

        max_duration = duration_time

        for l_duration, values in self.duration_buckets[job_id, task_id].items():
            if l_duration > max_duration:
                max_duration = l_duration
        self.max_duration[job_id, task_id] = max_duration
