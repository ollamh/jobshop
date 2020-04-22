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


        super(Plugin, self).apply_constraints()
