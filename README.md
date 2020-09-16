#Coralengine

The package dedicated for solving "job shop" problem - scheduling and assigning tasks to resources
considering resource availability, capacity, warmup and shutdown time, task priority and remaining time
for already running tasks.


##Configuration

###An example of a configuration dictionary:

        configuration = {
            'resources': ['GF', 'BN', 'BV'],
            'capacity': {'GF': 2},
            'warmups': {'GF': 0, 'BN': 0},
            'shutdowns': {'GF': 0, 'BN': 0},
            'resource_calendar_start': datetime(2020, 4, 6),
            'resource_calendar': {
                'GF': {
                    '0': [(9, 13), (14, 18)],  # Mon
                    '1': [(9, 13), (14, 18)],  # Tue
                    '2': [(9, 13), (14, 18)],  # Wed
                    '3': [(9, 13), (14, 18)],  # Thu
                    '4': [(9, 13), (14, 17)],  # Fri
                },
                'BN': {
                    '0': [(0, 24)],
                    '1': [(0, 24)],
                    '2': [(0, 24)],
                    '3': [(0, 24)],
                    '4': [(0, 24)],
                },
                'BV': {
                    '0': [(0, 24)],
                    '1': [(0, 24)],
                    '2': [(0, 24)],
                    '3': [(0, 24)],
                    '4': [(0, 24)],
                },
                'T1': {
                    '0': [(0, 24)],
                    '1': [(0, 24)],
                    '2': [(0, 24)],
                    '3': [(0, 24)],
                    '4': [(0, 24)],
                },
                'T2': {
                    '0': [(0, 24)],
                    '1': [(0, 24)],
                    '2': [(0, 24)],
                    '3': [(0, 24)],
                    '4': [(0, 24)],
                },
                'PK': {
                    '0': [(0, 24)],
                    '1': [(0, 24)],
                    '2': [(0, 24)],
                    '3': [(0, 24)],
                    '4': [(0, 24)],
                }
            }
        }

`resources` - list of all resources available
`capacity` - capacity of each resource, if no info provided, by default it is set to `1`
`warmups` - time to warmup resource (in hours)
`shutdown` - time to shutdown resource (in hours)
`resource_calendar_start` - the initial datetime for the planning (?).
 **More likely it will become parameter of the jobs list**
 `resource_calendar` - Resource calendar.


###An example of a job list:

        jobs = [
            {"tasks": [('GF', 14), ('BN', 20)], "priority": 1, "running": {"time_left": 4}},
            {"tasks": [('GF', 13)], "priority": 1},
            {"tasks": [('GF', 15)], "priority": 1},
            {"tasks": [('GF', 17)], "priority": 1}
        ]

`tasks` - ordered list of tasks in format (<Resource>, task duration time (in hours))
`priority` - bigger number represents higher priority
`runnning` - section indicates the fact the task is already running and contains info about `time_left` (in hours)


##Usage

###An example of the solver usage:

    coralengine.solvers.flexible_job_shop import FlexibleJobShop
    fjs = FlexibleJobShop(configuration, jobs)
    fjs.prepare_data()
    fjs.apply_constraints()
    fjs.set_objective()
    fjs.run_solver()
    fjs.prepare_output()


###Additional methods:

Will plot the solution:

    fjs.print_plotter()


Resource calendar methods:

    -- fjs.convert_solution()

### Notes

When choosing the right tick value, you need to see your data and tend to reduce the time waste. As an example,
when you're dealing with software development, the minimum time period is an hour (or 30 minutes in some cases),
so, tick here could be 1 or 2.
On the other hand when the schedule is tend to be more precise, e.g. machine manufacturing process, the tick can
be set to 4 or 6 (15 or 10 minutes) in order to reduce the time waste in case of multiple quick operations.   

#TODO:
- Resource calendar
    - add tasks fixed for a certain datetime as the list of datetimes + length in hours (2020-04-25 09:00, 4)
- Find a solution to reduce total time for a single job to free some space for a consequent tasks for the same 
resource (commented out the soft deadlines functionality as it was causing infeasible solution in certain conditions)
