#!/usr/bin/python
# -*- coding: utf-8 -*-
import collections
from .base import BasePlugin

import logging
_logger = logging.getLogger(__name__)


class Plugin(BasePlugin):

    def __init__(self, configuration, jobs, *args, **kwargs):
        self.priorities = collections.defaultdict(lambda: collections.defaultdict(list))
        self.job_priority = {}
        for job_id, job in enumerate(jobs):
            self.job_priority[job_id] = job.get('priority') or 1
        self.max_job_priority = max(self.job_priority.values())
        super(Plugin, self).__init__(*args, **kwargs)

    def prepare_jobs(self, jobs):
        _logger.debug('Call prepare data on priority plugin')
        for job_id, job in enumerate(jobs):
            running = job.pop('running', False)
            if running:
                # Increase job priority to the global max priority + 1
                self.job_priority[job_id] = self.max_job_priority + 1
                job['priority'] = self.job_priority[job_id]
                # Set first task time of the job to time left
                job['tasks'][0] = (job['tasks'][0][0], running['time_left'])
        return jobs

    def prepare_data(self):
        _logger.debug('Call prepare data on priority plugin')
        super().prepare_data()

    def apply_constraints(self):
        _logger.debug('Call apply constraints on priority plugin')


        super(Plugin, self).apply_constraints()
