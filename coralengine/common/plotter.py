import numpy as np
from random import randint
import matplotlib.pyplot as plt
import matplotlib.patches as patches

from .utils import get_solution_by_resource


class Plotter:

    def __init__(self, solution):
        self.plt = plt
        self.solution = solution
        self.fig, self.ax = plt.subplots()

    def plot(self):
        colors = 'rgbymc'
        jobs_priorities = self.solution.keys()
        y_tickslabels = []
        y_pos = np.arange(len(jobs_priorities))
        x_max = 0

        for i, job_priority in enumerate(jobs_priorities):
            y_tickslabels.append(f"{job_priority}")
            solution = self.solution[job_priority]
            y = y_pos[i]
            for cur in solution:
                x = cur.start_value
                self.ax.add_patch(
                    patches.Rectangle(
                        (x, y),  # (x,y)
                        max(cur.duration, 0.5),  # width
                        1,  # height
                        # color=colors[i % len(colors)],
                        color=colors[randint(0, len(colors)-1)],
                        alpha=0.6
                    )
                )
                self.plt.text(
                    x + max((cur.duration - len(str(cur.machine)))/2, cur.duration/2),
                    y+1/2, f"{cur.machine}", fontsize=14, color='black', rotation=0)
                x_max = max(x_max, x + cur.duration)
        axes = self.plt.gca()
        axes.set_xlim([0, x_max])
        axes.set_ylim([0, len(y_pos)])

        self.ax.set_xlabel('Time')
        self.ax.set_ylabel('Jobs')

        self.ax.set_yticks([float(n) + 0.5 for n in y_pos])
        self.ax.set_yticklabels(y_tickslabels)

        self.plt.show()


class ResourcePlotter:

    def __init__(self, solution):
        self.solution = solution
        self.plt = plt
        self.fig, self.ax = plt.subplots()

        # Resources
        self.resources = list(set([task.machine for task in self.solution.values()]))
        self.resources.sort()

    def plot(self):
        colors = 'rgbymc'

        y_tickslabels = []
        y_pos = np.arange(len(self.resources))
        x_max = 0

        for i, resource in enumerate(self.resources):
            y_tickslabels.append(f"{resource}")
            y = y_pos[i]
            text_line_pos = 1 / 8  # height / 8
            tasks = get_solution_by_resource(self.solution, resource)
            for job_id, task_id, task in tasks:
                x = task.start
                self.ax.add_patch(
                    patches.Rectangle(
                        (x, y),  # (x,y)
                        max(task.duration, 0.5),  # width
                        1,  # height
                        # color=colors[i % len(colors)],
                        color=colors[randint(0, len(colors) - 1)],
                        alpha=0.6
                    )
                )
                self.plt.text(
                    x + task.duration / 2,
                    y + 1 / 2 + text_line_pos,
                    f"{job_id}.{task_id}", fontsize=14, color='black', rotation=0)
                x_max = max(x_max, x + task.duration)
                text_line_pos = text_line_pos * -1  # make next label a bit upper/lower then prev

        axes = self.plt.gca()
        axes.set_xlim([0, x_max])
        axes.set_ylim([0, len(y_pos)])

        self.ax.set_xlabel('Time')
        self.ax.set_ylabel('Resources')

        self.ax.set_yticks([float(n) + 0.5 for n in y_pos])
        self.ax.set_yticklabels(y_tickslabels)

        self.plt.show()
