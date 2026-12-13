"""Reusable maze generator module for the A-Maze-ing project."""

from collections import deque
import random
from typing import Optional

NORTH: int = 1
EAST: int = 2
SOUTH: int = 4
WEST: int = 8

DIRECTIONS: list[tuple[str, int, int, int, int]] = [
    ("N", 0, -1, NORTH, SOUTH),
    ("E", 1, 0, EAST, WEST),
    ("S", 0, 1, SOUTH, NORTH),
    ("W", -1, 0, WEST, EAST),
]

PATTERN_42: list[tuple[int, int]] = [
    (0, 0), (4, 0), (5, 0), (6, 0),
    (0, 1), (6, 1),
    (0, 2), (1, 2), (2, 2), (4, 2), (5, 2), (6, 2),
    (2, 3), (4, 3),
    (2, 4), (4, 4), (5, 4), (6, 4),
]


class MazeGenerator:
    """Generate 2D mazes with bitmask walls and solve shortest paths.

    Example:
        >>> gen = MazeGenerator(width=20, height=15, perfect=True, seed=42)
        >>> grid = gen.grid
        >>> path = gen.get_shortest_path()
    """

    def __init__(
        self,
        width: int,
        height: int,
        entry: tuple[int, int] = (0, 0),
        exit_pos: Optional[tuple[int, int]] = None,
        perfect: bool = False,
        seed: Optional[int] = None,
    ) -> None:
        """Initialize the maze parameters and generate the maze.

        Args:
            width: Number of columns in the maze (must be >= 2).
            height: Number of rows in the maze (must be >= 2).
            entry: Starting (x, y) coordinates inside the maze.
            exit_pos: Target (x, y) coordinates; defaults to bottom-right.
            perfect: If True, generate a single-path spanning tree maze.
            seed: Optional integer seed for reproducible generation.

        Raises:
            ValueError: If dimensions or coordinates are invalid.
        """
        if width < 2 or height < 2:
            raise ValueError("Width and height must be at least 2.")
        self.width: int = width
        self.height: int = height
        self.entry: tuple[int, int] = entry
        self.exit_pos: tuple[int, int] = (
            exit_pos if exit_pos is not None else (width - 1, height - 1)
        )
        self.perfect: bool = perfect
        self.seed: Optional[int] = seed
        self._rng: random.Random = random.Random(seed)
        self.grid: list[list[int]] = []
        self.blocked_cells: set[tuple[int, int]] = set()
        self.pattern_omitted: bool = False
        self._validate_endpoints()
        self.generate()

    def _compute_42_cells(self) -> set[tuple[int, int]]:
        """Return grid coordinates forming the centered '42' pattern."""
        if self.width < 9 or self.height < 7:
            self.pattern_omitted = True
            return set()
        self.pattern_omitted = False
        offset_x: int = (self.width - 7) // 2
        offset_y: int = (self.height - 5) // 2
        return {(offset_x + dx, offset_y + dy) for dx, dy in PATTERN_42}

    def _validate_endpoints(self) -> None:
        """Check that entry and exit are valid and distinct."""
        ex, ey = self.entry
        xx, xy = self.exit_pos
        if not (0 <= ex < self.width and 0 <= ey < self.height):
            raise ValueError("Entry coordinates are out of bounds.")
        if not (0 <= xx < self.width and 0 <= xy < self.height):
            raise ValueError("Exit coordinates are out of bounds.")
        if self.entry == self.exit_pos:
            raise ValueError("Entry and exit coordinates must be different.")
        blocked: set[tuple[int, int]] = self._compute_42_cells()
        if self.entry in blocked or self.exit_pos in blocked:
            raise ValueError(
                "Entry or exit cannot overlap with the '42' pattern."
            )

    def _in_bounds(self, x: int, y: int) -> bool:
        """Return True if (x, y) lies inside the maze grid."""
        return 0 <= x < self.width and 0 <= y < self.height

    def _remove_wall(self, x1: int, y1: int, x2: int, y2: int) -> None:
        """Open the shared wall between two adjacent cells."""
        dx: int = x2 - x1
        dy: int = y2 - y1
        for _, dir_dx, dir_dy, wall, opp_wall in DIRECTIONS:
            if dx == dir_dx and dy == dir_dy:
                self.grid[y1][x1] &= ~wall
                self.grid[y2][x2] &= ~opp_wall
                return

    def _restore_wall(self, x1: int, y1: int, x2: int, y2: int) -> None:
        """Close the shared wall between two adjacent cells."""
        dx: int = x2 - x1
        dy: int = y2 - y1
        for _, dir_dx, dir_dy, wall, opp_wall in DIRECTIONS:
            if dx == dir_dx and dy == dir_dy:
                self.grid[y1][x1] |= wall
                self.grid[y2][x2] |= opp_wall
                return

    def _open_degree(self, x: int, y: int) -> int:
        """Count how many open passages leave cell (x, y)."""
        cell: int = self.grid[y][x]
        closed: int = (
            ((cell & NORTH) != 0)
            + ((cell & EAST) != 0)
            + ((cell & SOUTH) != 0)
            + ((cell & WEST) != 0)
        )
        return 4 - closed

    def _has_2x2_open_area(self) -> bool:
        """Return True if any 2x2 block has zero internal walls."""
        for top_y in range(self.height - 1):
            for left_x in range(self.width - 1):
                if (
                    (self.grid[top_y][left_x] & EAST) == 0
                    and (self.grid[top_y + 1][left_x] & EAST) == 0
                    and (self.grid[top_y][left_x] & SOUTH) == 0
                    and (self.grid[top_y][left_x + 1] & SOUTH) == 0
                ):
                    return True
        return False

    def _has_3x3_open_area(self) -> bool:
        """Return True if any 3x3 block has zero internal walls."""
        for top_y in range(self.height - 2):
            for left_x in range(self.width - 2):
                if self._is_3x3_block_open(left_x, top_y):
                    return True
        return False

    def _is_3x3_block_open(self, left_x: int, top_y: int) -> bool:
        """Check if all internal edges of a 3x3 block are open."""
        for dy in range(3):
            for dx in range(2):
                if (self.grid[top_y + dy][left_x + dx] & EAST) != 0:
                    return False
        for dy in range(2):
            for dx in range(3):
                if (self.grid[top_y + dy][left_x + dx] & SOUTH) != 0:
                    return False
        return True

    def _carve_spanning_tree(self) -> None:
        """Carve a perfect spanning tree using iterative DFS."""
        visited: set[tuple[int, int]] = set(self.blocked_cells)
        visited.add(self.entry)
        stack: list[tuple[int, int]] = [self.entry]

        while stack:
            cx, cy = stack[-1]
            neighbors: list[tuple[int, int]] = []
            for _, dx, dy, _, _ in DIRECTIONS:
                nx: int = cx + dx
                ny: int = cy + dy
                if self._in_bounds(nx, ny) and (nx, ny) not in visited:
                    neighbors.append((nx, ny))
            if neighbors:
                nx, ny = self._rng.choice(neighbors)
                self._remove_wall(cx, cy, nx, ny)
                visited.add((nx, ny))
                stack.append((nx, ny))
            else:
                stack.pop()

    def _braid_maze(self) -> None:
        """Remove dead-ends to create loops without 3x3 open areas."""
        cells: list[tuple[int, int]] = [
            (x, y)
            for y in range(self.height)
            for x in range(self.width)
            if (x, y) not in self.blocked_cells
        ]
        self._rng.shuffle(cells)

        for x, y in cells:
            if self._open_degree(x, y) > 1:
                continue
            candidates: list[tuple[int, int]] = []
            for _, dx, dy, wall, _ in DIRECTIONS:
                nx: int = x + dx
                ny: int = y + dy
                if (
                    self._in_bounds(nx, ny)
                    and (nx, ny) not in self.blocked_cells
                    and (self.grid[y][x] & wall) != 0
                ):
                    candidates.append((nx, ny))
            self._rng.shuffle(candidates)
            candidates.sort(key=lambda pos: self._open_degree(pos[0], pos[1]))
            self._open_best_candidate(x, y, candidates)

    def _open_best_candidate(
        self, x: int, y: int, candidates: list[tuple[int, int]]
    ) -> None:
        """Open one candidate wall while avoiding 3x3 open areas."""
        for nx, ny in candidates:
            self._remove_wall(x, y, nx, ny)
            if not self._has_2x2_open_area():
                return
            self._restore_wall(x, y, nx, ny)
        for nx, ny in candidates:
            self._remove_wall(x, y, nx, ny)
            if not self._has_3x3_open_area():
                return
            self._restore_wall(x, y, nx, ny)

    def generate(self) -> None:
        """Build or rebuild the maze grid."""
        self.blocked_cells = self._compute_42_cells()
        self.grid = [
            [15 for _ in range(self.width)] for _ in range(self.height)
        ]
        self._carve_spanning_tree()
        if not self.perfect:
            self._braid_maze()

    def set_seed(self, seed: Optional[int]) -> None:
        """Update the random seed and reset the internal RNG."""
        self.seed = seed
        self._rng = random.Random(seed)

    def get_shortest_path(self) -> str:
        """Find the shortest path from entry to exit using BFS.

        Returns:
            A string of 'N', 'E', 'S', 'W' moves.
        """
        queue: deque[tuple[int, int]] = deque([self.entry])
        parent: dict[
            tuple[int, int], Optional[tuple[tuple[int, int], str]]
        ] = {self.entry: None}

        while queue:
            cx, cy = queue.popleft()
            if (cx, cy) == self.exit_pos:
                return self._reconstruct_path(parent, (cx, cy))

            for letter, dx, dy, wall, _ in DIRECTIONS:
                if (self.grid[cy][cx] & wall) == 0:
                    nx: int = cx + dx
                    ny: int = cy + dy
                    if self._in_bounds(nx, ny) and (nx, ny) not in parent:
                        parent[(nx, ny)] = ((cx, cy), letter)
                        queue.append((nx, ny))
        return ""

    def _reconstruct_path(
        self,
        parent: dict[
            tuple[int, int], Optional[tuple[tuple[int, int], str]]
        ],
        target: tuple[int, int],
    ) -> str:
        """Trace parent pointers back from target to entry."""
        steps: list[str] = []
        curr: Optional[tuple[int, int]] = target
        while curr is not None and parent[curr] is not None:
            prev_info = parent[curr]
            if prev_info is None:
                break
            prev_pos, move = prev_info
            steps.append(move)
            curr = prev_pos
        steps.reverse()
        return "".join(steps)

    def to_hex_lines(self) -> list[str]:
        """Convert the maze grid into rows of lowercase hex characters."""
        lines: list[str] = []
        for row in self.grid:
            lines.append("".join(f"{cell:x}" for cell in row))
        return lines
