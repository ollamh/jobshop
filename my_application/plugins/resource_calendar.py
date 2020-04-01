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
        for resource in self._resource_calendar.keys():
            self.resource_availability_periods[resource] = get_resource_schedule(
                self._start_date, resource, self._resource_calendar, days=self._horizon_days)

    def prepare_data(self):
        pass

    def apply_constraints(self):
        pass
