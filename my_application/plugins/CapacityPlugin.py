#!/usr/bin/python
# -*- coding: utf-8 -*-
from plugins.BasePlugin import BasePlugin


class CapacityPlugin(BasePlugin):

    def prepare(self):
        self.__prepared_data = self.data.get('capacity')
        super().prepare()

    def apply_constraints(self):
        self.model.append({'capacity': self.__prepared_data})
        print('Call apply constraints on CapacityMixin')
        super(CapacityPlugin, self).apply_constraints()
