#!/usr/bin/python
"""
1. The jobs are assigned to a resource
2. The resource can work on the multiple jobs of the same type according to it's capacity
3. The job has start, end and interval
4. The job can be dependent on the other job end times (start not before than or start right after than)
5. Resource can have time for warm-up and downtime after the job
6. The resource can have timetable ( + extra work slots, + extra stops)
7. The minimum job interval is 10 minutes (?)
8. The job planning horizon is not fixed
9. The task need to be splitted according to the slots available (machine calendar). The possible solution is described here
https://groups.google.com/forum/?hl=en#!searchin/or-tools-discuss/FlexibleJobShop$20with$20Machine$20Calendars%7Csort:date/or-tools-discuss/DA_4Pniwhn8/BH2vO5K1BgAJ
https://www.slideshare.net/PhilippeLaborie/conditional-interval-variables-a-powerful-concept-for-modeling-and-solving-complex-scheduling-problems
https://github.com/google/or-tools/issues/1223
10. Maintenance time https://github.com/google/or-tools/issues/897
"""
# Times in tenth of hour (6 = 1 hour)
JOBS = {
    'job0': [('G', 216), ('BN', 18), ('T1', 9), ('T2', 4), ('PK', 6), ('SP', 432)],
    'job1': [('G', 216), ('BV', 8), ('T2', 9), ('PK', 2), ('SP', 216)],
    'job3': [('G', 216), ('BN', 9), ('T2', 9), ('T1', 3), ('PK', 2), ('SP', 144)]
}

MACHINES_CAPACITY = {
    'G': 2,
    'SP': 999
}

from ortools.sat.python import cp_model
import collections


def CapacityJobShopSat():
    """Minimal jobshop problem."""
    # Create the model.
    model = cp_model.CpModel()

    jobs_data = list(JOBS.values())
    all_machines = list(set([task[0] for job in JOBS.values() for task in job]))
    machines_count = len(all_machines)
    horizon = sum([task[1] for job in JOBS.values() for task in job])

    # Named tuple to store information about created variables.
    task_type = collections.namedtuple('task_type', 'start end interval')
    # Named tuple to manipulate solution information.
    assigned_task_type = collections.namedtuple('assigned_task_type',
                                                'start job index duration')

    # Creates job intervals and add to the corresponding machine lists.
    all_tasks = {}
    machine_to_intervals = collections.defaultdict(list)

    for job_id, job in enumerate(JOBS.values()):
        for task_id, task in enumerate(job):
            machine = task[0]
            duration = task[1]
            suffix = '_%i_%i' % (job_id, task_id)
            start_var = model.NewIntVar(0, horizon, 'start' + suffix)
            end_var = model.NewIntVar(0, horizon, 'end' + suffix)
            interval_var = model.NewIntervalVar(start_var, duration, end_var,
                                                'interval' + suffix)
            all_tasks[job_id, task_id] = task_type(
                start=start_var, end=end_var, interval=interval_var)
            machine_to_intervals[machine].append(interval_var)

    # Create and add disjunctive constraints.
    for machine in all_machines:
        capacity = MACHINES_CAPACITY.get(machine, 1)
        if capacity > 1:
            model.AddCumulative()
        model.AddNoOverlap(machine_to_intervals[machine])

        # Precedences inside a job.
    for job_id, job in enumerate(jobs_data):
        for task_id in range(len(job) - 1):
            model.Add(all_tasks[job_id, task_id + 1].start >= all_tasks[job_id, task_id].end)

    # Makespan objective.
    obj_var = model.NewIntVar(0, horizon, 'makespan')
    model.AddMaxEquality(obj_var, [
        all_tasks[job_id, len(job) - 1].end
        for job_id, job in enumerate(jobs_data)
    ])
    model.Minimize(obj_var)

    # Solve model.
    solver = cp_model.CpSolver()
    status = solver.Solve(model)

    if status == cp_model.OPTIMAL:
        # Create one list of assigned tasks per machine.
        assigned_jobs = collections.defaultdict(list)
        for job_id, job in enumerate(jobs_data):
            for task_id, task in enumerate(job):
                machine = task[0]
                assigned_jobs[machine].append(
                    assigned_task_type(
                        start=solver.Value(all_tasks[job_id, task_id].start),
                        job=job_id,
                        index=task_id,
                        duration=task[1]))

        # Create per machine output lines.
        output = ''
        for machine in all_machines:
            # Sort by starting time.
            assigned_jobs[machine].sort()
            sol_line_tasks = 'Machine ' + str(machine) + ': '
            sol_line = '           '

            for assigned_task in assigned_jobs[machine]:
                name = 'job_%i_%i' % (assigned_task.job, assigned_task.index)
                # Add spaces to output to align columns.
                sol_line_tasks += '%-10s' % name

                start = assigned_task.start
                duration = assigned_task.duration
                sol_tmp = '[%i,%i]' % (start, start + duration)
                # Add spaces to output to align columns.
                sol_line += '%-10s' % sol_tmp

            sol_line += '\n'
            sol_line_tasks += '\n'
            output += sol_line_tasks
            output += sol_line

        # Finally print the solution found.
        print('Optimal Schedule Length: %i' % solver.ObjectiveValue())
        print(output)


CapacityJobShopSat()