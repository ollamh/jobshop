#!/usr/bin/python
# -*- coding: utf-8 -*-
from .base import BasePlugin

import logging
_logger = logging.getLogger(__name__)


class Plugin(BasePlugin):

    def __init__(self, *args, **kwargs):
        self.priority_data = {
            job_id: job.get('priority', 1) for job_id, job in enumerate(self.jobs)
        }
        super(Plugin, self).__init__(*args, **kwargs)

    def prepare_data(self):
        _logger.debug('Call prepare data on priority plugin')
        super().prepare_data()

    def apply_constraints(self):
        _logger.debug('Call apply constraints on priority plugin')
        # for machine_id, machine_priorities in priorities.items():
        #     # XXX: We sort priority as reverse, but in fact we consider the priority '1' is most important.
        #     # Otherwise the model.Add(lesser priority start > bigger priority start) should have an opposite sign '<'
        #     # which doesn't make sense
        #     machine_priority_keys = sorted(machine_priorities.keys(), reverse=True)
        #     for j, machine_priority in enumerate(machine_priority_keys):
        #         try:
        #             lesser_priority_starts = priorities[machine_id][machine_priority - 1]
        #             current_priority_starts = priorities[machine_id][machine_priority]
        #         except KeyError:
        #             continue
        #         else:
        #             # XXX: Find another way to check intersection of two intervals other than their domain values
        #             for current_priority_start, current_presence in current_priority_starts:
        #                 for lesser_priority_start, lesser_presence in lesser_priority_starts:
        #                     current_priority_domain = cp_model.Domain.FromIntervals(
        #                         list(zip(current_priority_start.Proto().domain[::2],
        #                                  current_priority_start.Proto().domain[1::2])))
        #                     lesser_priority_domain = cp_model.Domain.FromIntervals(
        #                         list(zip(lesser_priority_start.Proto().domain[::2],
        #                                  lesser_priority_start.Proto().domain[1::2])))
        #                     if not current_priority_domain.IntersectionWith(lesser_priority_domain).IsEmpty():
        #                         model.Add(lesser_priority_start > current_priority_start).OnlyEnforceIf(
        #                             [current_presence, lesser_presence])

        super(Plugin, self).apply_constraints()
