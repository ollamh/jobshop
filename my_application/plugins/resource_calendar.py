import collections
from datetime import datetime

from common.utils import get_resource_schedule

from .base import BasePlugin


class Plugin(BasePlugin):

    def __init__(self, *args, **kwargs):
        self._resource_calendar = self.configuration['resource_calendar']
        self._warmups = self.configuration.get('warmups') or collections.defaultdict(lambda: 0)
        self._shutdowns = self.configuration.get('shutdowns') or collections.defaultdict(lambda: 0)
        self._horizon_days = self.horizon // self.tick // 24 + 1
        self._start_date = datetime.now()
        self.resource_availability_periods = collections.defaultdict(list)
        self.resource_pacing_ranges = collections.defaultdict(list)
        self.resource_non_pacing_ranges = collections.defaultdict(list)
        self.duration_buckets = collections.defaultdict(list)

        for resource in self._resource_calendar.keys():
            self.resource_availability_periods[resource] = get_resource_schedule(
                self._start_date, resource, self._resource_calendar, days=self._horizon_days)

            res = self._calculate_ranges(self.resource_availability_periods[resource])
            self.resource_pacing_ranges[resource] = res['resource_pacing_ranges']
            self.resource_non_pacing_ranges[resource] = res['resource_non_pacing_ranges']
            # self.range_count[resource] = res['range_count']

    def prepare_data(self):
        for job_id, job in enumerate(self.jobs):
            print(f'Working on the {job_id}')
            previous_end = None
            for task_id, task in enumerate(job['tasks']):
                machine = task[0]
                duration_time = task[1]
                # self._calculate_duration_buckets(task)

    def apply_constraints(self):
        pass

    def _calculate_ranges(self, ranges):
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
    # def _calculate_duration_buckets(self, task):
    #     machine = task[0]
    #     duration_time = task[1]

    #     for range_id, rang in enumerate(ranges):
    #         for i in range(rang[0], rang[1]):
    #             sum_pacing = 0
    #             if (i + duration_time + self._warmups[machine] + self._shutdowns[machine]) <= rang[1]:
    #                 self.duration_buckets[duration_time + self._warmups[machine] + self._shutdowns[machine]].append(i)
    #                 sum_pacing = 0
    #             else:
    #                 remaining = duration_time + self._warmups[machine] + self._shutdowns[machine] - (rang[1] - i)
    #                 for j in range((range_id + 1), range_count + 1):
    #                     if remaining <= ranges[j][1] - ranges[j][0]:
    #                         for z in range(range_id, j):
    #                             sum_pacing = sum_pacing + self._shutdowns[machine] + self.resource_non_pacing_ranges[z + 1] + self._warmups[machine]
    #                         self.duration_buckets[duration_time + sum_pacing].append(i)
    #                         break
    #                     else:
    #                         remaining = remaining - (ranges[j][1] - ranges[j][0])
