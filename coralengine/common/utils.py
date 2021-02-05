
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


def convert_date_to_period(start_date, date, tick=6):
    """
    Convert date into a planning period
    :param start_date: Reference date of planning period start
    :param date: The date
    :param tick: a planning period unit (default is 60 minutes)
    :return: Number of planning period units between start date and date
    """
    tick = timedelta(minutes=60 // tick)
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
    :param schedule: Dict of {<dayofweek>: [(<work start>, <work end>), ...]
    :return: List of tuples (start of working period datetime, period duration)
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


def get_recurrent_schedule_by_hours(start_date: datetime, schedule: dict, hours: int) -> List:
    """
    Generates list of datetimes from resource recurrent schedule. Will continue processing till reach number of hours
    required.
    :param start_date: Datetime to start from
    :param schedule: Dict of {<dayofweek>: [(<work start>, <work end>), ...]
    :param hours: Number of hours to cover with the schedule
    :return: List of tuples (start of working period datetime, period duration)
    """
    res = []
    hours_counter = 0
    gen = iter(rrule.rrule(freq=rrule.DAILY, dtstart=start_date.date()))
    while True:
        next_day = next(gen)
        periods = schedule.get(str(next_day.weekday()))
        logger.debug(f'Periods {periods}')
        if not periods:
            continue
        for st, fi in periods:
            length = fi - st
            period_hours = int(math.floor(st))
            minutes = int((st - period_hours) * 60)
            res.append((datetime(next_day.year, next_day.month, next_day.day, period_hours, minutes, 0), length))
            hours_counter += length
            logger.debug(f"Hours counter/target: {hours_counter}/{hours}")
        if hours_counter >= hours:
            break
    return res


def get_resource_schedule(start_date, department, schedules, days=1, tick=None, hours=None, extra=None, breaks=None):
    tick = tick or 6
    breaks_periods = []
    if department not in schedules:
        return []
    results = []
    if hours:
        department_schedule = get_recurrent_schedule_by_hours(start_date, schedules[department], hours)
    else:
        department_schedule = get_recurrent_schedule(start_date, schedules[department], days=days)
    if breaks:
        for brk in breaks:
            breaks_periods.append(
                (
                    brk.id,
                    convert_date_to_period(start_date, brk.start, tick=tick),
                    convert_date_to_period(start_date, brk.end, tick=tick)
                )
            )
    for period_start_date, period_length in department_schedule:
        converted_period_start = convert_date_to_period(start_date, period_start_date, tick=tick)
        converted_period_end = converted_period_start + period_length * tick
        logger.debug(f'Got converted period for {start_date} and {period_start_date}:'
                     f' {converted_period_start} - {converted_period_end}')
        if converted_period_start > 0:
            converted_period = [(converted_period_start, converted_period_end)]
        else:
            if converted_period_end > 0:
                converted_period = [(0, converted_period_end)]
            else:
                continue
        converted_period = get_periods_without_breaks(converted_period, breaks_periods)
        results.extend(converted_period)
    results = sorted(results, key=lambda x: x[0])
    return combine_ranges(results), breaks_periods


def combine_ranges(ranges: List) -> List:
    """
    Combines the list of tuples according to the rule
    [(0, 2), (3, 5), (5, 7), (7, 10), (12, 14)] -> [(0, 2), (3, 10), (12, 14)]
    :param ranges: List of tuples
    :return: List of tuples
    """
    if not ranges or len(ranges) == 1:
        return ranges
    lranges = ranges.copy()
    output = []
    candidate = None
    range = lranges.pop(0)
    for next_range in lranges:
        if range[1] == next_range[0]:
            candidate = (range[0], next_range[1])
            range = candidate
        else:
            output.append(range)
            range = candidate = next_range
    if candidate:
        output.append(candidate)
    return output


def get_periods_without_breaks(periods: List[tuple], breaks: List[tuple]) -> List[tuple]:
    """
    Remove breaks from periods
    :param periods: List of tuples
    :param breaks: List of tuples (id, start, end)
    :return: List of tuples
    """
    breaks = sorted(breaks, key=lambda x: x[1])
    for break_period in breaks:
        remaining_periods = subtract_from_main_range(periods[-1], break_period)
        periods = remaining_periods or periods
    return list(filter(lambda x: x[1] - x[0] > 0, periods))


def subtract_ranges(range1, range2):
    """
    Subtraction of lesser range from the greater range in case of intersection, e.g.
        either range1 is inside range2
        or range2 is inside range1
    :param range1: Tuple (start, end)
    :param range2: Tuple (start, end)
    :return: List of tuples containing intersection of a remaining ranges from subtraction
    """
    st1, end1 = range1
    st2, end2 = range2
    if st1 >= st2 and end1 <= end2:
        return [(st2, st1), (end1, end2)]
    elif st2 >= st1 and end2 <= end1:
        return [(st1, st2), (end2, end1)]
    elif end2 >= end1 >= st2 >= st1:
        return [(st1, st2), (end1, end2)]
    elif end1 >= end2 >= st1 >= st2:
        return [(st2, st1), (end2, end1)]
    else:
        return []


def is_intersected(range1: tuple, range2: tuple) -> bool:
    """
    Check if two intervals are intersected
    :param range1: Tuple (start, end)
    :param range2: Tuple (start, end)
    :return: True/False
    """
    st1, end1 = range1
    st2, end2 = range2
    if end1 < st2 or st1 > end2:
        return False
    return True


def subtract_from_main_range(main_range, break_range):
    """
    Subtraction of a break range from the main range in case of intersection, e.g.
        either main range is inside break range
        or break is inside main range
        or two intersections between those
    :param main_range: Tuple (start, end)
    :param break_range: Tuple (id, start, end)
    :return: List of tuples containing intersection of a remaining ranges from subtraction
    """
    if not main_range:
        return []
    main_st, main_end = main_range
    break_id, break_st, break_end = break_range
    # Main inside break -> no output
    if main_st >= break_st and main_end <= break_end:
        return []
    elif break_st >= main_st and break_end <= main_end:
        return [(main_st, break_st), (break_end, main_end)]
    elif break_end >= main_end >= break_st >= main_st:
        return [(main_st, break_st)]
    elif main_end >= break_end >= main_st >= break_st:
        return [(break_end, main_end)]
    else:
        return []



def get_solution_by_resource(solution, resource):
    """
    Returns list of ordered tasks grouped by resource
    :return:
    """
    tasks = []
    for (job_id, task_id), assigned_task in solution.items():
        if assigned_task.machine == resource:
            tasks.append((job_id, task_id, assigned_task))
    tasks = sorted(tasks, key=lambda task: task[2].start)
    return tasks


def convert_solution(start_date, solution, datetime_format='%Y-%m-%d %H:%M:%S'):
    """
    Convert solution into datetime strings
    :param start_date: Start solution datetime
    :param solution: Solution dict
    :param datetime_format: String format of datetime output
    :return: Dict
    """
    output = {}
    if type(start_date) is str:
        start_date = datetime.strptime(start_date, datetime_format)
    for key, value in solution.items():
        res = {
            'start_date': (start_date + timedelta(hours=value.start)).strftime(datetime_format),
            'end_date': (start_date + timedelta(hours=value.end)).strftime(datetime_format)
        }

        if value.metadata:
            res.update({'metadata': value.metadata})
        output[str(key)] = res

    return output


def find_horizon_per_resource(jobs) -> dict:
    """
    Get total number of hours of work required from the resource.
    This is the first approach for the resource availability calculation
    :return: Dict
    """
    horizon = defaultdict(lambda: 0)

    for job in jobs:
        hour_counter = 0
        for resource, task_duration in job['tasks']:
            hour_counter += task_duration
            horizon[resource] += hour_counter

    return horizon
