
from collections import defaultdict
from typing import List
from datetime import datetime, timedelta, date, time
from dateutil import rrule
import math

import logging

logger = logging.getLogger(__name__)


def convert_to_datetime(date_string):
    if not date_string or isinstance(date_string, (datetime, date)):
        return date_string
    return datetime.strptime(date_string, '%Y-%m-%d %H:%M:%S')


def convert_to_date(date_string):
    if not date_string or isinstance(date_string, (datetime, date)):
        return date_string
    return datetime.strptime(date_string, '%Y-%m-%d')


def convert_date_to_period(start_date, date, tick=10):
    """
    Convert date into a planning period
    :param start_date: Reference date of planning period start
    :param date: The date
    :param tick: a planning period unit (default is 10 minutes)
    :return: Number of planning period units between start date and date
    """
    tick = timedelta(minutes=tick)
    result = math.ceil(float(
        (date - start_date).total_seconds()) / tick.total_seconds()) if date else 0
    return result


def get_breaks(schedules):
    """
    Gets schedules list in format {dayofweek(0-6): [tuple(working period start<int>, working period finish<int>)]}
    Returns breaks periods in the same format
    :param schedules:
    :return:
    """
    result = defaultdict(list)
    for dayofweek in range(0, 7):
        try:
            schedule = schedules[str(dayofweek)]
        except KeyError:
            result[dayofweek] = [(0, 24)]
        else:
            day = list(range(0, 25))
            for start, finish in schedule:
                work_period = list(range(start, finish))
                day = list(set(day) - set(work_period))
            hours = list(zip(day, day[1:]))
            flag = False
            first = last = None
            for idx, (i, j) in enumerate(hours):
                if not flag:
                    flag = True
                    first = i
                if i + 1 < j:
                    last = i
                if last is not None and first is not None or idx == len(hours) - 1:
                    last = i + 1
                    result[dayofweek].append((first, last))
                    first = last = None
                    flag = False
            if not hours:
                result[dayofweek] = []
    return result


def get_recurrent_schedule(start_date, schedule, days=7):
    """
    Creates a kwargs set for dateutil rrule initialization by given availability schedule per department
    :param schedule: List of {<dayofweek>: [(<work start>, <work end>), ...]
    :return: Dict of <dayofweek>: (kwargs, [(<work start>, <work end>), ...])
    """
    res = []
    for dayofweek, periods in schedule.items():
        rules = list(rrule.rrule(freq=rrule.DAILY, dtstart=start_date.date(), byweekday=[int(dayofweek)],
                                 until=start_date + timedelta(days=days)))
        for day in rules:
            for st, fi in periods:
                length = fi - st
                hours = int(math.floor(st))
                minutes = int((st - hours) * 60)
                res.append((datetime(day.year, day.month, day.day, hours, minutes, 0), length))
    return res


def get_resource_schedule(start_date, department, schedules, days=7, tick=None, extra=None, breaks=None):
    tick = tick or 10
    if not department in schedules:
        return []
    results = []
    department_schedule = get_recurrent_schedule(start_date, schedules[department], days=days)

    for period_start_date, period_length in department_schedule:
        converted_period_start = convert_date_to_period(start_date, period_start_date, tick=tick)
        # TODO: Look into this issue - the tick is not a right thing here
        converted_period_end = converted_period_start + period_length * 60 // tick
        logger.debug(f'Got converted period for {start_date} and {period_start_date}:'
                     f' {converted_period_start} - {converted_period_end}')
        if converted_period_start > 0:
            results.append((converted_period_start, converted_period_end))
        else:
            if converted_period_end > 0:
                results.append((0, converted_period_end))
    results = sorted(results, key=lambda x: x[0])
    return combine_ranges(results)


def combine_ranges(ranges: List) -> List:
    """
    Combines the list of tuples according to the rule
    [(0, 2), (3, 5), (5, 7), (7, 10)] -> [(0, 2), (3, 10)]
    :param ranges: List of tuples
    :return: List of tuples
    """
    if not ranges:
        return []
    ranges = ranges.copy()
    output = []
    candidate = None
    range = ranges.pop(0)
    for next_range in ranges:
        if range[1] == next_range[0]:
            candidate = (range[0], next_range[1])
            range = candidate
        else:
            output.append(range)
            range = next_range
    if candidate:
        output.append(candidate)
    return output
