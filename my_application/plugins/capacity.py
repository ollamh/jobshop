#!/usr/bin/python
# -*- coding: utf-8 -*-
from .base import BasePlugin


class Plugin(BasePlugin):

    def __init__(self, *args, **kwargs):
        self._capacity = dict(zip(self.resources, (1,) * len(self.resources)))
        self._capacity.update(self.configuration.get('capacity') or {})
        super(Plugin, self).__init__(*args, **kwargs)

    def prepare_data(self):
        super().prepare_data()

    def apply_constraints(self):
        print('Call apply constraints on capacity plugin')
        super(Plugin, self).apply_constraints()
