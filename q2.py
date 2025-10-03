"""
Sokoban Solver using SAT (Boilerplate)
--------------------------------------
Instructions:
- Implement encoding of Sokoban into CNF.
- Use PySAT to solve the CNF and extract moves.
- Ensure constraints for player movement, box pushes, and goal conditions.

Grid Encoding:
- 'P' = Player
- 'B' = Box
- 'G' = Goal
- '#' = Wall
- '.' = Empty space
"""

from pysat.formula import CNF
from pysat.solvers import Solver

# Directions for movement
DIRS = {'U': (-1, 0),'D': (1, 0),'L': (0, -1),'R': (0, 1)}


class SokobanEncoder:
    def __init__(self, grid, T):
        """
        Initialize encoder with grid and time limit.

        Args:
            grid (list[list[str]]): Sokoban grid.
            T (int): Max number of steps allowed.
        """
        self.grid = grid
        self.T = T
        self.N = len(grid)
        self.M = len(grid[0])

        self.goals = []
        self.boxes = []
        self.player_start = None

        # Parse grid to fill goals, boxes, and player position
        self._parse_grid()
        self.num_boxes = len(self.boxes)

        # CNF formula object
        self.cnf = CNF()

    def _parse_grid(self):
        """Parse grid to find player, boxes, and goals."""
        for r in range(self.N):
            for c in range(self.M):
                cell = self.grid[r][c]
                if cell == 'G':
                    self.goals.append((r, c))
                elif cell == 'B':
                    self.boxes.append((r, c))
                elif cell == 'P':
                    self.player_start = (r, c)

    # ---------------- Variable Encoding ----------------
    def var_player(self, x, y, t):
        """
        Variable ID for player at (x, y) at time t.
        """
        return 1 + y + (x * self.M) + (t * self.N * self.M)

    def var_box(self, b, x, y, t):
        """
        Variable ID for box b at (x, y) at time t.
        """
        player_vars_total = self.N * self.M * (self.T + 1)
        return 1 + y + (x * self.M) + (t * self.N * self.M) + ((b + 1) * player_vars_total)

    # ---------------- Encoding Logic ----------------
    def encode(self):
        """
        Build CNF constraints for Sokoban:
        - Initial state
        - Valid moves (player + box pushes)
        - Non-overlapping boxes
        - Goal condition at final timestep
        """

        # valid cells
        free_cells = []
        for r in range(self.N):
            for c in range(self.M):
                if self.grid[r][c] != '#':
                    free_cells.append((r, c))

        # 1. Initial conditions
        self.cnf.append([self.var_player(self.player_start[0], self.player_start[1], 0)])

        for b, (bx, by) in enumerate(self.boxes):
            self.cnf.append([self.var_box(b, bx, by, 0)])

        # 2. Goal conditions (boxes must be on goals at time T)
        for b in range(self.num_boxes):
            goal_clause = []
            for (gx, gy) in self.goals:
                goal_clause.append(self.var_box(b, gx, gy, self.T))
            self.cnf.append(goal_clause)

        # 3. State validity (player and boxes)
        for t in range(self.T + 1):

            # exactly one player position
            player_options = []
            for (r, c) in free_cells:
                player_options.append(self.var_player(r, c, t))
            self.cnf.append(player_options)

            # at most one player per cell
            for i in range(len(player_options)):
                for j in range(i + 1, len(player_options)):
                    self.cnf.append([-player_options[i], -player_options[j]])

            # exactly one position per box
            for b in range(self.num_boxes):
                box_options = []
                for (r, c) in free_cells:
                    box_options.append(self.var_box(b, r, c, t))
                self.cnf.append(box_options)

                # at most one cell per box
                for i in range(len(box_options)):
                    for j in range(i + 1, len(box_options)):
                        self.cnf.append([-box_options[i], -box_options[j]])

            # no overlap: player vs box / box vs box
            for r, c in free_cells:
                for b in range(self.num_boxes):
                    self.cnf.append([-self.var_box(b, r, c, t), -self.var_player(r, c, t)])

                for b1 in range(self.num_boxes):
                    for b2 in range(b1 + 1, self.num_boxes):
                        self.cnf.append([-self.var_box(b1, r, c, t),
                            -self.var_box(b2, r, c, t)])

        # 4. Movements
        for t in range(self.T):

            for r, c in free_cells:
                curr_player = self.var_player(r, c, t)

                # Player can stay or move
                next_positions = [self.var_player(r, c, t + 1)]

                for dr, dc in DIRS.values():
                    nr, nc = r + dr, c + dc
                    if 0 <= nr < self.N and 0 <= nc < self.M and self.grid[nr][nc] != '#':
                        next_positions.append(self.var_player(nr, nc, t + 1))

                self.cnf.append([-curr_player] + next_positions)

                # Box pushing rules
                for dr, dc in DIRS.values():
                    nr, nc = r + dr, c + dc

                    if not (0 <= nr < self.N and 0 <= nc < self.M and self.grid[nr][nc] != '#'):
                        continue

                    next_player = self.var_player(nr, nc, t + 1)

                    for b in range(self.num_boxes):
                        box_here = self.var_box(b, nr, nc, t)

                        # destination after push
                        fr, fc = nr + dr, nc + dc
                        if not (0 <= fr < self.N and 0 <= fc < self.M and self.grid[fr][fc] != '#'):
                            self.cnf.append([-curr_player, -box_here, -next_player])
                            continue

                        # avoid pushing into another box
                        for other in range(self.num_boxes):
                            if other == b:
                                continue
                            self.cnf.append([-curr_player, -box_here,
                                            -self.var_box(other, fr, fc, t),
                                            -next_player])

                        # actual push 
                        self.cnf.append([-curr_player, -box_here,
                                        -next_player,
                                        self.var_box(b, fr, fc, t + 1)])

            # 5. Boxes stay if not moved
            for b in range(self.num_boxes):
                for r, c in free_cells:
                    curr_box = self.var_box(b, r, c, t)
                    next_box = self.var_box(b, r, c, t + 1)
                    player_there = self.var_player(r, c, t + 1)

                    # stay condition
                    self.cnf.append([-curr_box, next_box, player_there])

        return self.cnf


def decode(model, encoder):
    """
    Decode SAT model into list of moves ('U', 'D', 'L', 'R').
    """
    N, M, T = encoder.N, encoder.M, encoder.T

    # helper: find player position at time t
    def get_player_at_time(t):
        for r in range(N):
            for c in range(M):
                if encoder.grid[r][c] != '#':
                    if encoder.var_player(r, c, t) in model:
                        return (r, c)
        return None

    moves = []
    pos = get_player_at_time(0)

    for t in range(1, T + 1):
        nxt = get_player_at_time(t)
        if not pos or not nxt:
            return "-1"

        if pos == nxt:
            continue

        dr, dc = nxt[0] - pos[0], nxt[1] - pos[1]

        for mv, (mr, mc) in DIRS.items():
            if (dr, dc) == (mr, mc):
                moves.append(mv)
                break

        pos = nxt

    return "".join(moves)


def solve_sokoban(grid, T):
    """
    DO NOT MODIFY THIS FUNCTION.
    """
    encoder = SokobanEncoder(grid, T)
    cnf = encoder.encode()

    with Solver(name="g3") as solver:
        solver.append_formula(cnf)

        if not solver.solve():
            return -1

        model = solver.get_model()
        if not model:
            return -1

        return decode(model, encoder)