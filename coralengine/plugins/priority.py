#!/usr/bin/python
# -*- coding: utf-8 -*-
import collections

from ortools.sat.python import cp_model

from .base import BasePlugin

import logging
_logger = logging.getLogger(__name__)


class Plugin(BasePlugin):

    def __init__(self, ctx, *args, **kwargs):
        self.ctx = ctx
        self.ctx.priorities = collections.defaultdict(lambda: collections.defaultdict(list))
        self.ctx.job_priority = {}
        # Save initial position of a job in the jobs list
        for i, job in enumerate(self.ctx.jobs):
            job.update({'index': i})
        # Re-order jobs by max priority
        self.ctx.jobs = sorted(self.ctx.jobs, key=lambda job: job.get('priority') or 1, reverse=True)
        for job_id, job in enumerate(self.ctx.jobs):
            self.ctx.job_priority[job_id] = job.get('priority') or 1
        self.ctx.max_job_priority = max(self.ctx.job_priority.values())
        for job_id, job in enumerate(self.ctx.jobs):
            running = job.pop('running', False)
            if running:
                # Increase job priority to the global max priority + 1
                self.ctx.job_priority[job_id] = self.ctx.max_job_priority + 1
                job['priority'] = self.ctx.job_priority[job_id]
                # Set first task time of the job to time left
                job['tasks'][0] = (job['tasks'][0][0], running['time_left'])

    def apply_constraints(self, ctx) -> None:
        """
        Since we have a strong relation between resource calendar and priority, we had to
        integrate those two entities
        :return: None
        """
        for machine_id, machine_priorities in ctx.priorities.items():
            machine_priority_keys = sorted(machine_priorities.keys(), reverse=True)
            for j, machine_priority in enumerate(machine_priority_keys):
                try:
                    lesser_priority_starts = ctx.priorities[machine_id][machine_priority - 1]
                    current_priority_starts = ctx.priorities[machine_id][machine_priority]
                except KeyError:
                    continue
                else:
                    # XXX: Find another way to check intersection of two intervals other than their domain values
                    for lesser_priority_start, lesser_presence in lesser_priority_starts:
                        for current_priority_start, current_presence in current_priority_starts:
                            # current_priority_domain = cp_model.Domain.FromIntervals(
                            #     list(zip(current_priority_start.Proto().domain[::2],
                            #              current_priority_start.Proto().domain[1::2])))
                            # lesser_priority_domain = cp_model.Domain.FromIntervals(
                            #     list(zip(lesser_priority_start.Proto().domain[::2],
                            #              lesser_priority_start.Proto().domain[1::2])))
                            # if not current_priority_domain.IntersectionWith(lesser_priority_domain).IsEmpty():
                            ctx.model.Add(lesser_priority_start >= current_priority_start).OnlyEnforceIf(
                                [current_presence, lesser_presence])
