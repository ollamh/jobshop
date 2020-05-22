#!/usr/bin/python
# -*- coding: utf-8 -*-
from .base import BasePlugin

import logging
_logger = logging.getLogger(__name__)


class Plugin(BasePlugin):

    def __init__(self, ctx, *args, **kwargs):
        self.ctx = ctx
        self._capacity = dict(zip(self.ctx.resources, (1,) * len(self.ctx.resources)))
        self._capacity.update(self.ctx.configuration.get('capacity') or {})
        super(Plugin, self).__init__(*args, **kwargs)

    def apply_constraints(self, ctx):
        _logger.debug('Call apply constraints on capacity plugin')
        for machine_id in self._capacity.keys():
            intervals = ctx.intervals_per_resources[machine_id]
            if len(intervals) > 1:
                if self._capacity[machine_id] > 1:
                    ctx.model.AddCumulative(intervals, ctx.machine_demands[machine_id], self._capacity[machine_id])
                else:
                    ctx.model.AddNoOverlap(intervals)
