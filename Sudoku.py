# -*- coding: utf-8 -*-
"""Sudoku
A Sudoku solver using Constraint Satisfaction Problem (CSP) techniques with
Minimum Remaining Values (MRV), Least Constraining Value (LCV), and Forward Checking.
Includes a Matplotlib-based dashboard for visualization and interaction.
Original file is located at
    https://colab.research.google.com/drive/1jIrp_QGODIczS5B9UR4BvcL-Sa_DARUP
"""

import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.widgets import Button, Slider
import threading
import time

class SudokuCSP:
    def __init__(self, initial_board):
        self.N = 9
        self.initial_board = initial_board
        self.variables = [(r, c) for r in range(9) for c in range(9)]
        self.initial_domains = {}
        for r in range(9):
            for c in range(9):
                if initial_board[r][c] != 0:
                    self.initial_domains[(r, c)] = [initial_board[r][c]]
                else:
                    self.initial_domains[(r, c)] = list(range(1, 10))

        self.reset()

    def reset(self):
        self.nodes = 0
        self.backtracks = 0
        self.solutions = 0

    def is_peer(self, var1, var2):
        r1, c1 = var1
        r2, c2 = var2

        if r1 == r2: return True # Same Row
        if c1 == c2: return True # Same Col

        row_start1, col_start1 = (r1 // 3) * 3, (c1 // 3) * 3
        row_start2, col_start2 = (r2 // 3) * 3, (c2 // 3) * 3
        if row_start1 == row_start2 and col_start1 == col_start2:
            return True

        return False

    def is_consistent(self, var, value, assignment):
        for v_other, val_other in assignment.items():
            if self.is_peer(var, v_other) and val_other == value:
                return False
        return True
    #Minimum Remaining Values
    def select_unassigned_var(self, domains, assignment):
        unassigned = [v for v in self.variables if v not in assignment]
        return min(unassigned, key=lambda v: (len(domains[v]), v))
    #Least Constraining Value
    def order_domain_values(self, var, domains, assignment):
        def eliminated_count(value):
            cnt = 0
            for v in self.variables:
                if v == var or v in assignment:
                    continue
                if self.is_peer(var, v):
                    for val2 in domains[v]:
                        if val2 == value:
                            cnt += 1
            return cnt

        values = list(domains[var])
        values.sort(key=eliminated_count)
        return values

    def forward_check(self, var, value, domains):
        new_domains = {v: list(domains[v]) for v in domains}
        removed = {v: [] for v in domains}
        new_domains[var] = [value]

        for v in self.variables:
            if v == var:
                continue

            if self.is_peer(var, v):
                new = []
                for val in new_domains[v]:
                    if val == value:
                        removed[v].append(val)
                    else:
                        new.append(val)

                if not new:
                    return None, removed
                new_domains[v] = new

        return new_domains, removed

    def backtrack_generator(self, domains=None, assignment=None):
        if domains is None:
            domains = {v: list(self.initial_domains[v]) for v in self.variables}
        if assignment is None:
            assignment = {}
            for v in self.variables:
                if len(domains[v]) == 1:
                    assignment[v] = domains[v][0]

        self.nodes += 1

        if len(assignment) == len(self.variables):
            self.solutions += 1
            yield ('solution', dict(assignment))
            return

        var = self.select_unassigned_var(domains, assignment)
        yield ('mrv', var, domains[var])

        lcv_order = self.order_domain_values(var, domains, assignment)
        yield ('lcv', var, lcv_order)

        for value in lcv_order:
            if not self.is_consistent(var, value, assignment):
                yield ('pruned', var, value)
                continue
            assignment[var] = value
            yield ('assign', var, value, dict(assignment))
            fc = self.forward_check(var, value, domains)

            if fc[0] is None:
                yield ('fc_fail', var, value, fc[1])
                del assignment[var]
                self.backtracks += 1
                yield ('unassign', var, dict(assignment))
                continue

            new_domains, removed = fc
            yield ('fc_ok', var, value, removed)
            for e in self.backtrack_generator(new_domains, assignment):
                yield e
                if e[0] == 'solution':
                    return

            del assignment[var]
            self.backtracks += 1
            yield ('unassign', var, dict(assignment))

class SudokuDashboard:
    def __init__(self, board, speed=0.01):
        self.speed = speed
        self.csp = SudokuCSP(board)
        self.gen = None
        self.running = False
        self.assignment = {}
        for r in range(9):
            for c in range(9):
                if board[r][c] != 0:
                    self.assignment[(r,c)] = board[r][c]

        self.domains = {v: list(self.csp.initial_domains[v]) for v in self.csp.variables}
        self.highlight = None
        self._build_ui()
        self.update_metrics()

    def _build_ui(self):
        plt.close('all')
        self.fig = plt.figure(figsize=(12, 8))
        # board area
        self.ax_board = self.fig.add_axes([0.05, 0.1, 0.55, 0.85])
        self.ax_board.axis('off')
        self.ax_board.set_aspect('equal')
        # control buttons
        ax_step = self.fig.add_axes([0.65, 0.85, 0.12, 0.05])
        ax_run = self.fig.add_axes([0.80, 0.85, 0.12, 0.05])
        ax_reset = self.fig.add_axes([0.65, 0.78, 0.12, 0.05])
        ax_solve = self.fig.add_axes([0.80, 0.78, 0.12, 0.05])
        self.btn_step = Button(ax_step, 'Step')
        self.btn_run = Button(ax_run, 'Run')
        self.btn_reset = Button(ax_reset, 'Reset')
        self.btn_solve = Button(ax_solve, 'Fast Forward')
        self.btn_step.on_clicked(self.on_step)
        self.btn_run.on_clicked(self.on_run)
        self.btn_reset.on_clicked(self.on_reset)
        self.btn_solve.on_clicked(self.on_solve_all)

        # sliders
        ax_speed = self.fig.add_axes([0.65, 0.70, 0.27, 0.03])
        self.slider_speed = Slider(ax_speed, 'Delay', 0.0, 0.5, valinit=self.speed)
        self.slider_speed.on_changed(self.on_speed)
        # metrics panel (text)
        self.ax_metrics = self.fig.add_axes([0.65, 0.1, 0.30, 0.55])
        self.ax_metrics.axis('off')
        self.metrics_text = self.ax_metrics.text(0, 1, '', va='top', family='monospace', fontsize=10)

        self.draw_board()
        plt.show(block=False)
    # Drawing
    def draw_board(self):
        self.ax_board.clear()
        self.ax_board.set_xlim(0, 9)
        self.ax_board.set_ylim(0, 9)
        self.ax_board.invert_yaxis()

        for i in range(10):
            lw = 2.5 if i % 3 == 0 else 0.5
            # horizontal
            self.ax_board.plot([0, 9], [i, i], color='black', linewidth=lw)
            # vertical
            self.ax_board.plot([i, i], [0, 9], color='black', linewidth=lw)

        # show domain sizes as small numbers
        for r in range(9):
            for c in range(9):
                val = self.assignment.get((r, c))
                is_fixed = self.csp.initial_board[r][c] != 0
                font_weight = 'bold' if is_fixed else 'normal'
                text_color = 'black' if is_fixed else 'blue'

                if val is not None:
                    self.ax_board.text(c + 0.5, r + 0.5, str(val),
                                     ha='center', va='center', fontsize=16,
                                     color=text_color, weight=font_weight)
                else:
                    d_size = len(self.domains.get((r,c), []))
                    if d_size < 9:
                        self.ax_board.text(c + 0.5, r + 0.8, f"d:{d_size}",
                                         ha='center', va='center', fontsize=7, color='gray')
        # highlight
        if self.highlight:
            r, c, val, typ = self.highlight
            color = 'lime' if typ == 'try' else 'red'
            rect = patches.Rectangle((c, r), 1, 1, linewidth=2, edgecolor=color, facecolor='none')
            self.ax_board.add_patch(rect)

            if typ == 'try':
                 self.ax_board.text(c + 0.5, r + 0.5, str(val),
                                     ha='center', va='center', fontsize=16,
                                     color='green', weight='bold')

        self.fig.canvas.draw_idle()

    # Metrics update
    def update_metrics(self, extra=None):
        m = self.csp
        txt = [
            "--- SUDOKU CSP ---",
            f"Nodes visited: {m.nodes}",
            f"Backtracks:    {m.backtracks}",
            f"Assigned:      {len(self.assignment)} / 81",
            "",
            f"Action: {extra.get('action') if extra else 'Idle'}",
            f"Cell:   {extra.get('var') if extra else '-'}",
            f"Value:  {extra.get('val') if extra else '-'}",
            "",
            "Constraints:",
            "- Row",
            "- Column",
            "- 3x3 Box",
        ]
        self.metrics_text.set_text("\n".join(txt))

    # Event handling of CSP generator events
    def handle_event(self, ev):
        typ = ev[0]

        if typ == 'mrv':
            _, var, domain = ev
            self.highlight = (var[0], var[1], None, 'focus')
            self.update_metrics({'action': 'MRV Select', 'var': var})
        elif typ == 'lcv':
            _, var, order = ev
            self.update_metrics({'action': 'LCV Order', 'var': var, 'val': str(order)})

        elif typ == 'assign':
            _, var, val, assign = ev
            self.assignment = dict(assign)
            self.highlight = (var[0], var[1], val, 'try')
            self.draw_board()
            self.update_metrics({'action': 'Assign', 'var': var, 'val': val})

        elif typ == 'fc_ok':
            _, var, val, removed = ev
            # apply removals for display
            for v, vals in removed.items():
                for vv in vals:
                    if vv in self.domains[v]:
                        self.domains[v].remove(vv)
            self.update_metrics({'action': 'Forward Check OK', 'var': var})

        elif typ == 'fc_fail':
            _, var, val, removed = ev
            self.highlight = (var[0], var[1], val, 'fail')
            self.draw_board()
            self.update_metrics({'action': 'FC Failed (Backtrack)', 'var': var})
            time.sleep(self.speed * 2)

        elif typ == 'unassign':
            _, var, assign = ev
            self.assignment = dict(assign)
            # rebuild domains snapshot
            self.domains = {v: list(self.csp.initial_domains[v]) for v in self.csp.variables}
            self.highlight = None
            self.draw_board()
            self.update_metrics({'action': 'Backtrack', 'var': var})

        elif typ == 'solution':
            _, assign = ev
            self.assignment = dict(assign)
            self.highlight = None
            self.draw_board()
            self.update_metrics({'action': 'SOLVED!'})
    # Controls
    def on_step(self, event):
        if self.gen is None:
            self.gen = self.csp.backtrack_generator()
        try:
            ev = next(self.gen)
            self.handle_event(ev)
        except StopIteration:
            self.update_metrics({'action': 'Finished'})

    def on_run(self, event):
        if self.gen is None:
            self.gen = self.csp.backtrack_generator()

        if self.running:
            self.running = False
            self.btn_run.label.set_text("Run")
        else:
            self.running = True
            self.btn_run.label.set_text("Pause")
            thread = threading.Thread(target=self._auto_loop, daemon=True)
            thread.start()

    def _auto_loop(self):
        while self.running:
            try:
                ev = next(self.gen)
                self.handle_event(ev)
                time.sleep(self.slider_speed.val)
            except StopIteration:
                self.running = False
                self.btn_run.label.set_text("Run")
                break

    def on_reset(self, event):
        self.csp.reset()
        self.gen = None
        self.running = False
        self.assignment = {}
        for r in range(9):
            for c in range(9):
                if self.csp.initial_board[r][c] != 0:
                    self.assignment[(r,c)] = self.csp.initial_board[r][c]
        self.domains = {v: list(self.csp.initial_domains[v]) for v in self.csp.variables}
        self.highlight = None
        self.draw_board()
        self.update_metrics()

    def on_solve_all(self, event):
        if self.gen is None:
            self.gen = self.csp.backtrack_generator()
        self.running = True
        self.btn_run.label.set_text("Pause")

        def run_to_end():
            while True:
                try:
                    ev = next(self.gen)
                    if ev[0] == 'solution':
                        self.handle_event(ev)
                        break
                except StopIteration:
                    break
            self.running = False
            self.btn_run.label.set_text("Run")

        thread = threading.Thread(target=run_to_end, daemon=True)
        thread.start()

    def on_speed(self, val):
        self.speed = val

if __name__ == "__main__":
    puzzle = [
        [5, 3, 0, 0, 7, 0, 0, 0, 0],
        [6, 0, 0, 1, 9, 5, 0, 0, 0],
        [0, 9, 8, 0, 0, 0, 0, 6, 0],
        [8, 0, 0, 0, 6, 0, 0, 0, 3],
        [4, 0, 0, 8, 0, 3, 0, 0, 1],
        [7, 0, 0, 0, 2, 0, 0, 0, 6],
        [0, 6, 0, 0, 0, 0, 2, 8, 0],
        [0, 0, 0, 4, 1, 9, 0, 0, 5],
        [0, 0, 0, 0, 8, 0, 0, 7, 9]
    ]

    dashboard = SudokuDashboard(puzzle, speed=0.01)
    plt.show()

