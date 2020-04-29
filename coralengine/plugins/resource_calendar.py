import collections
from typing import Dict
from datetime import datetime, timedelta

from ortools.sat.python import cp_model

from ..common.utils import get_resource_schedule, convert_to_datetime

from .base import BasePlugin

import logging
_logger = logging.getLogger(__name__)


class Plugin(BasePlugin):

    def __init__(self, *args, **kwargs):
        self._resource_calendar = self.configuration['resource_calendar']
        self._warmups = collections.defaultdict(lambda: 0)
        if self.configuration.get('warmups'):
            self._warmups.update(self.configuration['warmups'])
        self._shutdowns = collections.defaultdict(lambda: 0)
        if self.configuration.get('shutdowns'):
            self._shutdowns.update(self.configuration['shutdowns'])
        self._start_date = convert_to_datetime(self.configuration['resource_calendar_start']) or datetime.now()
        self.start_times = collections.defaultdict(list)
        # Global storage of variables.
        self.intervals_per_resources = collections.defaultdict(list)
        self.machine_presences = {}
        self.durations = {}
        self.starts = {}  # indexed by (job_id, task_id).
        self.presences = {}  # indexed by (job_id, task_id, alt_id).
        self.job_ends = []
        self.machine_demands = collections.defaultdict(list)
        self.task_precedences = collections.defaultdict(lambda: collections.defaultdict(list))
        # TODO: Move to the priority plugin
        self.priorities = collections.defaultdict(lambda: collections.defaultdict(list))
        self.job_priority = {}
        for job_id, job in enumerate(self.jobs):
            self.job_priority[job_id] = job.get('priority') or 1
        self.max_job_priority = max(self.job_priority.values())

        self.resource_availability_periods = collections.defaultdict(list)
        self.resource_pacing_ranges = collections.defaultdict(list)
        self.range_count = collections.defaultdict(int)
        self.resource_non_pacing_ranges = collections.defaultdict(list)
        self.duration_buckets = collections.defaultdict(lambda: collections.defaultdict(list))
        self.max_duration = collections.defaultdict(lambda: collections.defaultdict(int))

        # chains of resource
        # GF 42 -> BV 34 -> (T1 + T2) 40 -> P 4
        # GF -> BV -> T2

        resource_hours = {}
        for resource, resource_calendar in self._resource_calendar.items():
            resource_hours[resource] = get_resource_schedule(
                self._start_date, resource, self._resource_calendar,
                tick=self.tick, hours=self.horizon_per_resource[resource])

        max_hours = max([x[-1][1] for x in resource_hours.values()])

        for resource in self.horizon_per_resource.keys():
            self.horizon_per_resource[resource] += max_hours

        for resource in self._resource_calendar.keys():
            self.resource_availability_periods[resource] = get_resource_schedule(
                self._start_date, resource, self._resource_calendar,
                tick=self.tick, hours=self.horizon_per_resource[resource])

            # # [!] for debug only
            # if self.configuration.get('force_ranges', False):
            #     self.resource_availability_periods[resource] = self.configuration['force_ranges']
            # # [!] for debug only

            self.start_times[resource] = [(i[0], i[1] - 1) for i in self.resource_availability_periods[resource]]
            res = self._calculate_ranges(self.resource_availability_periods[resource])
            self.resource_pacing_ranges[resource] = res['spacing_range']
            self.resource_non_pacing_ranges[resource] = res['non_pacing_range']
            self.range_count[resource] = res['range_count']
        # Recalculate horizon using resource calendar
        self.horizon = self.calculate_horizon()
        super(Plugin, self).__init__(*args, **kwargs)

    def calculate_horizon(self) -> int:
        horizon = 0
        for availability_periods in self.resource_availability_periods.values():
            max_resource_horizon = availability_periods[-1][1]
            if max_resource_horizon > horizon:
                horizon = max_resource_horizon
        return horizon

    def prepare_data(self):
        for job_id, job in enumerate(self.jobs):
            _logger.debug(f'Working on the {job_id}')
            running = job.pop('running', False)
            if running:
                # Increase job priority to the global max priority + 1
                self.job_priority[job_id] = self.max_job_priority + 1
                job['priority'] = self.job_priority[job_id]
                # Set first task time of the job to time left
                job['tasks'][0] = (job['tasks'][0][0], running['time_left'])
            for task_id, task in enumerate(job['tasks']):
                self._calculate_duration_buckets(job_id, task_id, task)
        super(Plugin, self).prepare_data()

    def apply_constraints(self) -> None:
        for job_id, job in enumerate(self.jobs):
            previous_end = None
            _logger.debug(f'Applying constraints to the {job_id}')
            for task_id, task in enumerate(job['tasks']):
                self._make_constraints(job_id, task_id, task, previous_end)
        self._make_priority_constraints()
        super(Plugin, self).apply_constraints()

    def _make_priority_constraints(self) -> None:
        """
        Since we have a strong relation between resource calendar and priority, we had to
        integrate those two entities
        :return: None
        """
        for machine_id, machine_priorities in self.priorities.items():
            # XXX: We sort priority as reverse, but in fact we consider the priority '1' is most important.
            # Otherwise the model.Add(lesser priority start > bigger priority start) should have an opposite sign '<'
            # which doesn't make sense
            machine_priority_keys = sorted(machine_priorities.keys(), reverse=True)
            for j, machine_priority in enumerate(machine_priority_keys):
                try:
                    lesser_priority_starts = self.priorities[machine_id][machine_priority - 1]
                    current_priority_starts = self.priorities[machine_id][machine_priority]
                except KeyError:
                    continue
                else:
                    # XXX: Find another way to check intersection of two intervals other than their domain values
                    for current_priority_start, current_presence in current_priority_starts:
                        for lesser_priority_start, lesser_presence in lesser_priority_starts:
                            current_priority_domain = cp_model.Domain.FromIntervals(
                                list(zip(current_priority_start.Proto().domain[::2],
                                         current_priority_start.Proto().domain[1::2])))
                            lesser_priority_domain = cp_model.Domain.FromIntervals(
                                list(zip(lesser_priority_start.Proto().domain[::2],
                                         lesser_priority_start.Proto().domain[1::2])))
                            if not current_priority_domain.IntersectionWith(lesser_priority_domain).IsEmpty():
                                self.model.Add(lesser_priority_start >= current_priority_start).OnlyEnforceIf(
                                    [current_presence, lesser_presence])

    def _make_constraints(self, job_id, task_id, task, previous_end) -> None:
        resource, duration_time = task
        start_times = self.start_times[resource]
        # Create main interval for the task.
        suffix_name = '_j%i_t%i' % (job_id, task_id)
        start = self.model.NewIntVarFromDomain(
            cp_model.Domain.FromIntervals(start_times), 'start' + suffix_name)
        duration = self.model.NewIntVar(duration_time, self.max_duration[job_id, task_id],
                                   'duration' + suffix_name)
        end = self.model.NewIntVar(0, self.horizon, 'end' + suffix_name)
        interval = self.model.NewIntervalVar(start, duration, end,
                                        'interval' + suffix_name)

        # Store the start for the solution.
        self.starts[job_id, task_id] = start

        # Add precedence with previous task in the same job.
        # TODO: previous end is always 0..horizon, we have to define it probably as start + duration???
        # if previous_end:
        #     self.model.Add(start >= previous_end)
        previous_end = end
        # Create alternative intervals.
        all_bool_vars = []
        if len(self.duration_buckets[job_id, task_id].items()) > 1:
            # l_duration = alternative task duration
            # values = domain for start times
            # i = enumerate counter of all alternatives
            local_precendences = []
            for i, (l_duration, values) in enumerate(self.duration_buckets[job_id, task_id].items()):
                alt_suffix = '_j%i_t%i_a%i' % (job_id, task_id, l_duration)
                hours = cp_model.Domain.FromValues(values)
                l_start = self.model.NewIntVarFromDomain(
                    hours, 'start' + alt_suffix)
                l_duration = l_duration
                l_end = self.model.NewIntVar(0, self.horizon, 'end' + alt_suffix)

                bool_var = self.model.NewBoolVar('d' + alt_suffix)
                l_interval = self.model.NewOptionalIntervalVar(
                    l_start, l_duration, l_end, bool_var,
                    'interval' + alt_suffix)
                # TODO: see if we apply not to start but to l_start?? It seems that we have to apply
                # the constraint for start times to the original start times domain, not to the local
                # start times which are already respecting those time constraints
                self.model.AddLinearExpressionInDomain(start, hours).OnlyEnforceIf(bool_var)
                # Link the master variables with the local ones.
                self.model.Add(duration == l_duration).OnlyEnforceIf(bool_var)
                self.model.Add(start == l_start).OnlyEnforceIf(bool_var)
                # model.Add(l_end == l_start + l_duration).OnlyEnforceIf(bool_var)
                # TODO: Check whether we have to apply end constraint to global end and not to local end
                # looks like we have to
                self.model.Add(end == l_start + l_duration).OnlyEnforceIf(bool_var)
                all_bool_vars.append(bool_var)

                # Add the local interval to the right machine.
                self.intervals_per_resources[resource].append(l_interval)
                self.machine_presences[job_id, task_id, i, bool_var] = resource
                self.durations[job_id, task_id, i, bool_var] = l_duration
                self.priorities[resource][self.job_priority[job_id]].append((l_start, bool_var))

                # Store the presences for the solution.
                self.presences[(job_id, task_id, i)] = bool_var

                self.machine_demands[resource].append(1)

                local_precendences.append((l_start, l_end, bool_var))

            # Select exactly one presence variable.
            self.model.Add(sum(all_bool_vars) == 1)
            self.task_precedences[job_id][task_id].extend(local_precendences)
        else:
            self.intervals_per_resources[resource].append(interval)
            self.presences[(job_id, task_id, 0)] = 1
            # Last key part is always 1 because this is the only one alternative and it will be
            # chosen by the solver (hopefully)
            self.machine_presences[job_id, task_id, 0, 1] = resource
            # We take default task duration from the jobs list
            self.durations[job_id, task_id, 0, 1] = self.jobs[job_id]['tasks'][task_id][1]
            self.priorities[resource][self.job_priority[job_id]].append((start, 1))

            self.machine_demands[resource].append(1)
            self.task_precedences[job_id][task_id].append((start, end, 1))

        self.job_ends.append(previous_end)

        # Precedences inside a job.
        try:
            previous_tasks = self.task_precedences[job_id][task_id - 1]
            current_tasks = self.task_precedences[job_id][task_id]
        except IndexError:
            _logger.debug(f"{job_id}, {task_id} no precedences")
        else:
            for current_task in current_tasks:
                for previous_task in previous_tasks:
                    self.model.Add(
                        current_task[0] >= previous_task[1]
                    ).OnlyEnforceIf([current_task[2], previous_task[2]])

    @staticmethod
    def _calculate_ranges(ranges) -> Dict:
        spacing_range = {}
        non_pacing_range = {}
        range_count = 0

        for range_id, rang in enumerate(ranges):
            spacing_range[range_id] = rang[1] - rang[0]
            range_count = range_id
            if range_id == 0:
                previous_range = rang[1]
                non_pacing_range[0] = 0
            else:
                non_pacing_range[range_id] = rang[0] - previous_range
                previous_range = rang[1]
        non_pacing_range[range_id + 1] = 0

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
                    remaining = duration_time + self._warmups[resource] + self._shutdowns[resource] - (rang[1] - i)
                    for j in range((range_id + 1), range_count + 1):
                        if remaining <= ranges[j][1] - ranges[j][0]:
                            for z in range(range_id, j):
                                sum_pacing = (sum_pacing + self._shutdowns[resource] + non_pacing_ranges[z + 1] +
                                              self._warmups[resource])
                            self.duration_buckets[job_id, task_id][duration_time + sum_pacing].append(i)
                            break
                        else:
                            remaining = remaining - (ranges[j][1] - ranges[j][0])

        max_duration = duration_time

        for l_duration, values in self.duration_buckets[job_id, task_id].items():
            if l_duration > max_duration:
                max_duration = l_duration
        self.max_duration[job_id, task_id] = max_duration

    def convert_solution(self, datetime_format='%Y-%m-%d %H:%M:%s'):
        output = {}
        for key, value in self.solution.items():
            output[str(key)] = {
                'start_date': (self._start_date + timedelta(hours=value.start)).strftime(datetime_format),
                'end_date': (self._start_date + timedelta(hours=value.end)).strftime(datetime_format)
            }
        return output
