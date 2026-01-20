# Interactive Sudoku Solver (CSP)

A visualizer for solving Sudoku puzzles using Constraint Satisfaction Problem (CSP) techniques. This project implements advanced backtracking algorithms to solve puzzles efficiently while visualizing the internal decision-making process in real-time.

## Core Algorithms
Unlike naive backtracking, this solver utilizes heuristics to drastically reduce the search space:
* **Minimum Remaining Values (MRV):** Prioritizes cells with the fewest legal moves left.
* **Least Constraining Value (LCV):** Chooses values that rule out the fewest options for neighboring cells.
* **Forward Checking:** proactively prunes domains of related cells (peers) to detect dead ends early.

## Features
* **Interactive Dashboard:** Built with `matplotlib`.
* **Real-time Visualization:** Watch the algorithm place values, prune domains, and backtrack.
* **Controls:**
    * **Step:** Execute a single algorithmic step.
    * **Run/Pause:** Auto-solve with adjustable speed.
    * **Fast Forward:** Skip visualization and solve instantly.
    * **Speed Slider:** Adjust the delay between steps.

## Installation

1. Clone the repository:
   ```bash
   git clone [https://github.com/YOUR_USERNAME/sudoku-csp-visualizer.git](https://github.com/YOUR_USERNAME/sudoku-csp-visualizer.git)