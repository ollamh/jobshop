#!/usr/bin/python
# -*- coding: utf-8 -*-

from datetime import datetime
from ortools.sat.python import cp_model
from sortedcontainers import SortedList

from common.printer import SolutionPrinter
from common.plotter import Plotter

import collections

import logging
_logger = logging.getLogger(__name__)


class BasePlugin:

    def __init__(self):
        self.__prepared_data = None


    def prepare_data(self):
        pass


    def apply_constraints(self):
        pass
