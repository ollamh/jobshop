#!/usr/bin/python
# -*- coding: utf-8 -*-

import logging
_logger = logging.getLogger(__name__)


class BasePlugin:

    def __init__(self, *args, **kwargs):
        pass

    def prepare_jobs(self, jobs):
        pass

    def prepare_data(self):
        pass

    def apply_constraints(self):
        pass
