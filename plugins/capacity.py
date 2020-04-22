#!/usr/bin/python
# -*- coding: utf-8 -*-
from .base import BasePlugin

import logging
_logger = logging.getLogger(__name__)


class Plugin(BasePlugin):

    def __init__(self, *args, **kwargs):
        self._capacity = dict(zip(self.resources, (1,) * len(self.resources)))
        self._capacity.update(self.configuration.get('capacity') or {})
        super(Plugin, self).__init__(*args, **kwargs)

    def prepare_data(self):
        _logger.debug('Call prepare data on capacity plugin')
        super().prepare_data()

    def apply_constraints(self):
        _logger.debug('Call apply constraints on capacity plugin')
        for machine_id in self._capacity.keys():
            intervals = self.intervals_per_resources[machine_id]
            if len(intervals) > 1:
                # if capacity[machine_id] > 1:
                self.model.AddCumulative(intervals, self.machine_demands[machine_id], self._capacity[machine_id])
        super(Plugin, self).apply_constraints()
