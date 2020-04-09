import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as patches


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
                        color=colors[i % len(colors)],
                        alpha=0.6
                    )
                )
                self.plt.text(
                    x + (cur.duration - len(str(cur.machine)))/2,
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
