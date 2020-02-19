from __future__ import print_function

import collections
from ortools.sat.python import cp_model

TaskType = collections.namedtuple('TaskType', 'start end interval')
# Named tuple to manipulate solution information.
AssignedTaskType = collections.namedtuple('AssignedTaskType', 'machine start duration end')


class SolutionPrinter(cp_model.CpSolverSolutionCallback):
    """Print intermediate solutions."""

    def __init__(self):
        cp_model.CpSolverSolutionCallback.__init__(self)
        self.__solution_count = 0

    def on_solution_callback(self):
        """Called at each new solution."""
        print('Solution %i, time = %f s, objective = %i' %
              (self.__solution_count, self.WallTime(), self.ObjectiveValue()))
        self.__solution_count += 1


def flexible_jobshop(jobs=None, ranges=None, capacity=None, warmups=None, shutdowns=None):
    """Solve a small flexible jobshop problem."""
    # Data part.
    # jobs = [
    #     [[(3, 0), (1, 1), (5, 2)], [(2, 0), (4, 1), (6, 2)], [(2, 0), (3, 1), (1, 2)]],
    #     [[(2, 0), (3, 1), (4, 2)], [(1, 0), (5, 1), (4, 2)], [(2, 0), (1, 1), (4, 2)]],
    #     [[(2, 0), (1, 1), (4, 2)], [(2, 0), (3, 1), (4, 2)], [(3, 0), (1, 1), (5, 2)]]
    # ]  # yapf:disable
    jobs = jobs or [[('GF', 14), ('BN', 20)], [('GF', 13), ('BN', 15)], [('GF', 15), ('BN', 10)], [('GF', 17), ('BN', 5)]]
    capacity = capacity or {'GF': 2, 'BN': 1}
    # Default warmups and shutdowns are 0
    warmups = warmups or collections.defaultdict(lambda: 0)
    shutdowns = shutdowns or collections.defaultdict(lambda: 0)
    ranges = ranges or [(0, 20), (30, 40), (50, 100)]  # machine availability schedule
    spacing_range = {}
    non_pacing_range = {}
    previous_range = 0
    range_count = 0
    num_jobs = len(jobs)
    all_jobs = range(num_jobs)

    num_machines = 1
    all_machines = range(num_machines)

    # Model the flexible jobshop problem.
    model = cp_model.CpModel()

    horizon = 0
    for job_id, job in enumerate(ranges):
        horizon = job[1]

    print('Horizon = %i' % horizon)

    # Global storage of variables.
    intervals_per_resources = collections.defaultdict(list)
    machine_presences = {}
    durations = {}
    starts = {}  # indexed by (job_id, task_id).
    presences = {}  # indexed by (job_id, task_id, alt_id).
    job_ends = []
    machine_demands = collections.defaultdict(list)

    # Scan the jobs and create the relevant variables and intervals.
    for job_id, job in enumerate(jobs):
        previous_end = None
        for task_id, task in enumerate(job):

            # task = job[task_id]
            machine = task[0]
            duration_time = task[1]
            # num_alternatives = len(task)
            # pre-calculate start and corresponding duration w.r.t machine availability
            for range_id, rang in enumerate(ranges):
                spacing_range[range_id] = rang[1] - rang[0]
                range_count = range_id
                if range_id == 0:
                    previous_range = rang[1]
                    non_pacing_range[0] = 0
                else:
                    non_pacing_range[range_id] = rang[0] - previous_range
                    previous_range = rang[1]
            non_pacing_range[range_id + 1] = 0

            duration_buckets = collections.defaultdict(list)
            for range_id, rang in enumerate(ranges):
                for i in range(rang[0], rang[1]):
                    sum_pacing = 0
                    if (i + duration_time + warmups[machine] + shutdowns[machine]) <= rang[1]:
                        duration_buckets[duration_time + warmups[machine] + shutdowns[machine]].append(i)
                        sum_pacing = 0
                    else:
                        remaining = duration_time + warmups[machine] + shutdowns[machine] - (rang[1] - i)
                        for j in range((range_id + 1), range_count + 1):
                            if remaining <= ranges[j][1] - ranges[j][0]:
                                for z in range(range_id, j):
                                    sum_pacing = sum_pacing + shutdowns[machine] + non_pacing_range[z + 1] + warmups[machine]
                                duration_buckets[duration_time + sum_pacing].append(i)
                                break
                            else:
                                remaining = remaining - (ranges[j][1] - ranges[j][0])
            print(machine, duration_buckets)
            max_duration = duration_time

            for l_duration, values in duration_buckets.items():
                if l_duration > max_duration:
                    max_duration = l_duration

            # Create main interval for the task.
            suffix_name = '_j%i_t%i' % (job_id, task_id)
            start = model.NewIntVarFromDomain(
                    cp_model.Domain.FromIntervals(ranges), 'start' + suffix_name)
            duration = model.NewIntVar(duration_time, max_duration,
                                        'duration' + suffix_name)
            end = model.NewIntVar(0, horizon, 'end' + suffix_name)
            interval = model.NewIntervalVar(start, duration, end,
                                            'interval' + suffix_name)

            # Store the start for the solution.
            starts[(job_id, task_id)] = start

            # Add precedence with previous task in the same job.
            # TODO: previous end is always 0..horizon, we have to define it probably as start + duration???
            if previous_end:
                model.Add(start >= previous_end)
            previous_end = end
            # Create alternative intervals.
            all_bool_vars = []
            if len(duration_buckets.items()) > 1:
                # l_duration = alternative task duration
                # values = domain for start times
                # i = enumerate counter of all alternatives
                for i, (l_duration, values) in enumerate(duration_buckets.items()):
                    alt_suffix = '_j%i_t%i_a%i' % (job_id, task_id, l_duration)
                    hours = cp_model.Domain.FromValues(values)
                    l_start = model.NewIntVarFromDomain(
                       hours, 'start' + alt_suffix)
                    l_duration = l_duration
                    l_end = model.NewIntVar(0, horizon, 'end' + alt_suffix)

                    bool_var = model.NewBoolVar('d' + alt_suffix)
                    l_interval = model.NewOptionalIntervalVar(
                       l_start, l_duration, l_end, bool_var,
                       'interval' + alt_suffix)
                    # TODO: see if we apply not to start but to l_start?? It seems that we have to apply
                    # the constraint for start times to the original start times domain, not to the local
                    # start times which are already respecting those time constraints
                    model.AddLinearExpressionInDomain(start, hours).OnlyEnforceIf(bool_var)
                    # Link the master variables with the local ones.
                    model.Add(duration == l_duration).OnlyEnforceIf(bool_var)
                    model.Add(start == l_start).OnlyEnforceIf(bool_var)
                    # model.Add(l_end == l_start + l_duration).OnlyEnforceIf(bool_var)
                    # TODO: Check whether we have to apply end constraint to global end and not to local end
                    # looks like we have to
                    model.Add(end == l_start + l_duration).OnlyEnforceIf(bool_var)
                    all_bool_vars.append(bool_var)

                    # Add the local interval to the right machine.
                    intervals_per_resources[machine].append(l_interval)
                    machine_presences[job_id, task_id, i, bool_var] = machine
                    durations[job_id, task_id, i, bool_var] = l_duration

                    # Store the presences for the solution.
                    presences[(job_id, task_id, i)] = bool_var

                    machine_demands[machine].append(1)

                # Select exactly one presence variable.
                model.Add(sum(all_bool_vars) == 1)
            else:
                intervals_per_resources[machine].append(interval)
                presences[(job_id, task_id, 0)] = 1
                # Last key part is always 1 because this is the only one alternative and it will be
                # chosen by the solver (hopefully)
                machine_presences[job_id, task_id, 0, 1] = machine
                # We take default task duration from the jobs list
                durations[job_id, task_id, 0, 1] = jobs[job_id][task_id][1]

                machine_demands[machine].append(1)

        job_ends.append(previous_end)

    # Create machines constraints
    for machine_id in capacity.keys():
        intervals = intervals_per_resources[machine_id]
        if len(intervals) > 1:
            # if capacity[machine_id] > 1:
            model.AddCumulative(intervals, machine_demands[machine_id], capacity[machine_id])
            # else:
            #     model.AddNoOverlap(intervals)

    # Makespan objective
    makespan = model.NewIntVar(0, horizon, 'makespan')
    model.AddMaxEquality(makespan, job_ends)
    model.Minimize(makespan)

    print(model.Validate())

    # Solve model.
    solver = cp_model.CpSolver()
    solver.parameters.search_branching = cp_model.FIXED_SEARCH
    solution_printer = SolutionPrinter()
    status = solver.SolveWithSolutionCallback(model, solution_printer)

    if status not in [cp_model.OPTIMAL, cp_model.FEASIBLE]:
        print(f'{solver.ResponseStats()}')
        return

    # assigned_jobs = collections.defaultdict(list)
    # for job_id, job in enumerate(all_jobs):
    #     for task_id, task in enumerate(job):
    #         machine = task[0]
    #         assigned_jobs[machine].append(
    #             AssignedTaskType(
    #                 start=solver.Value(all_tasks[job_id, task_id].start),
    #                 job=job_id,
    #                 index=task_id,
    #                 duration=task[1]))

    # Print final solution.
    solution = {}
    for job_id in all_jobs:
        print('Job %i:' % job_id)
        for task_id in range(len(jobs[job_id])):
            start_value = solver.Value(starts[(job_id, task_id)])
            machine = -1
            duration = -1
            selected = -1

            for _, _, alt_id in filter(lambda presence: (presence[0], presence[1]) == (job_id, task_id),
                                       presences.keys()):
                if solver.Value(presences[(job_id, task_id, alt_id)]):
                    machine = machine_presences[(job_id, task_id, alt_id, presences[(job_id, task_id, alt_id)])]
                    # TODO: check why intervals per resources is list
                    # interval = intervals_per_resources[(machine, job_id, task_id, alt_id)][0]
                    duration = durations[(job_id, task_id, alt_id, presences[(job_id, task_id, alt_id)])]
                    end = start_value + duration
                    selected = alt_id
                    solution[job_id, task_id] = AssignedTaskType(
                        machine=machine, start=start_value, duration=duration, end=end)
            print(
                '  task_%i_%i starts at %i ends at %i (alt %i, machine %s, duration %i)' %
                (job_id, task_id, start_value, end, selected, machine, duration))

    print('Solve status: %s' % solver.StatusName(status))
    print('Optimal objective value: %i' % solver.ObjectiveValue())
    print('Statistics')
    print('  - conflicts : %i' % solver.NumConflicts())
    print('  - branches  : %i' % solver.NumBranches())
    print('  - wall time : %f s' % solver.WallTime())

    return solution

# flexible_jobshop(capacity={'GF': 1}, jobs=[[('GF', 12)], [('GF', 13)]], ranges=[(0, 11), (15, 35)])
