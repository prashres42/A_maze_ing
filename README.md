*This project has been created as part of the 42 curriculum by <ppourraj>, <prashres>.*

# A-Maze-ing

## Description

A-Maze-ing generates a maze from a configuration file, writes it to a file
in a hexadecimal format, and shows it in the terminal with ANSI colours.
The goal is to produce valid mazes (closed borders, coherent walls, a
hidden "42" pattern made of closed cells) and to solve them with the
shortest path from an entry to an exit.

Main features:

- A maze can be **perfect** (exactly one path between any two cells) or
  **not perfect** (loops exist, so there are several routes).
- The result is saved in the output file: the hex grid, the entry, the
  exit and the shortest path.
- The terminal display lets you regenerate the maze, show or hide the
  path, and change the wall colours.
- The generation code is a **reusable module** called `mazegen`,
  packaged as a `.whl` / `.tar.gz`.
- A seed makes a maze reproducible.

## Instructions

Requirements: Python 3.10 or later.

```
make install     # install flake8, mypy and build
make run         # python3 a_maze_ing.py config.txt
make debug       # run with pdb
make lint        # flake8 + mypy (flags required by the subject)
make lint-strict # flake8 + mypy --strict
make build       # build mazegen-*.whl and mazegen-*.tar.gz in the repo root
make clean       # remove caches and build folders
```

Run the program by hand:

```
python3 a_maze_ing.py config.txt
```

Interactive menu after the maze is shown:

| Choice | Action                                                  |
| ------ | ------------------------------------------------------- |
| 1      | Generate a new maze (new random seed) and rewrite file  |
| 2      | Show / hide the shortest path                           |
| 3      | Change the colour of the walls                          |
| 4      | Quit                                                    |

If the maze is too small for the "42" pattern (width < 9 or height < 7),
the pattern is left out and a message is printed on the error output.

### Configuration file

One `KEY=VALUE` per line. Empty lines and lines starting with `#` are
ignored. Keys are not case sensitive. Spaces around keys and values are
allowed. Comments must be on their own line (no comment after a value).

| Key         | Type            | Mandatory | Example           | Meaning                                  |
| ----------- | --------------- | --------- | ----------------- | ---------------------------------------- |
| WIDTH       | integer >= 2    | yes       | `WIDTH=20`        | Number of cells per row                  |
| HEIGHT      | integer >= 2    | yes       | `HEIGHT=15`       | Number of rows                           |
| ENTRY       | `x,y`           | yes       | `ENTRY=0,0`       | Entry cell, inside the maze              |
| EXIT        | `x,y`           | yes       | `EXIT=19,14`      | Exit cell, different from ENTRY          |
| OUTPUT_FILE | file name       | yes       | `OUTPUT_FILE=maze.txt` | File that receives the maze         |
| PERFECT     | `True`/`False`  | yes       | `PERFECT=False`   | Perfect maze or maze with loops          |
| SEED        | integer         | no        | `SEED=42`         | Same seed = same maze. Without it, random |

Rules: `x` is the column (0 on the left), `y` is the row (0 at the top).
ENTRY and EXIT must be inside the maze and must not be on a cell of the
"42" pattern. `True` and `False` must be written exactly like this.
Any error (missing key, bad value, unreadable file) prints a clear
message and the program exits with code 1, without a traceback.

Example:

```
# Default configuration for A-Maze-ing
WIDTH=20
HEIGHT=15
ENTRY=0,0
EXIT=19,14
OUTPUT_FILE=maze.txt
PERFECT=False
```

### Output file format

- `HEIGHT` lines of `WIDTH` hexadecimal digits, one digit per cell.
  Bits: North = 1, East = 2, South = 4, West = 8. A bit set to 1 means
  the wall is closed. Example: `d` = 13 = 1 + 4 + 8 = walls N, S, W.
- An empty line.
- The entry `x,y`.
- The exit `x,y`.
- The shortest path from entry to exit, as letters `N`, `E`, `S`, `W`.

All lines end with `\n`.

## Algorithms

**Generation (perfect maze): iterative depth-first search** (recursive
backtracker). Starting at the entry, the generator moves to a random
unvisited neighbour and removes the wall between the two cells. When
there is no unvisited neighbour, it goes back along the stack. Every cell
is visited once, so the result is a spanning tree: connected and without
loops. The cells of the "42" pattern are never visited, so they stay
closed.

**Non-perfect maze: braiding.** After the tree is built, the dead-ends
(cells with only one opening) are visited in random order. For each one,
a wall towards a neighbour is removed, which creates a loop. A wall is
only removed if it does not create an open area of 2x2 cells (first try)
or 3x3 cells (second try), because the subject forbids large open areas.
If neither is possible, the dead-end stays. This is why a few dead-ends
remain, mostly around the "42".

**Shortest path: breadth-first search (BFS).** BFS explores the maze
layer by layer, so the first time it reaches the exit the path is the
shortest. Parents are saved to rebuild the path in letters.

**Why these choices:**

- DFS gives long, winding corridors, which makes a nice maze to look at.
- It is written without recursion, so large mazes do not hit Python's
  recursion limit (1000).
- Braiding keeps the generator simple: one tree algorithm plus one pass.
- BFS is simple and always correct on an unweighted grid.

## Reusable module: `mazegen`

The generator lives in `src/mazegen/` and is built as a package.

Install from the files at the root of the repository:

```
pip install mazegen-1.0.0-py3-none-any.whl
```

Use it:

```python
from mazegen import MazeGenerator

maze = MazeGenerator(
    width=20,
    height=15,
    entry=(0, 0),
    exit_pos=(19, 14),
    perfect=False,
    seed=42,
)

print(maze.get_shortest_path())   # for example "SSEENW..."
for line in maze.to_hex_lines():  # one hex string per row
    print(line)
print(maze.grid[0][0])            # raw integer of the cell (x=0, y=0)
```

| Parameter  | Default     | Meaning                                      |
| ---------- | ----------- | -------------------------------------------- |
| `width`    | required    | Cells per row, at least 2                    |
| `height`   | required    | Number of rows, at least 2                   |
| `entry`    | `(0, 0)`    | Entry cell `(x, y)`                          |
| `exit_pos` | bottom right | Exit cell `(x, y)`                          |
| `perfect`  | `False`     | `True` = no loops                            |
| `seed`     | `None`      | Integer for a reproducible maze              |

Useful members: `grid` (list of rows of ints), `blocked_cells` (the "42"
cells), `generate()` (build a new maze, with the same generator state),
`set_seed(seed)` (reset the random generator), `get_shortest_path()`
(string of `N/E/S/W`, empty if no path) and `to_hex_lines()`.
Invalid arguments raise `ValueError`.

Rebuild the package after every change in `src/`:

```
make build
```

## Team and project management

- **Roles:** We both were present and planning during the creation of generator,
  algorithms, display, config parsing and packaging.
- **Planning:** Our path to the project was
  config parser, then generator, then output file, then display, then
  packaging and README. 
- **What worked well:** Planning and working together.
- **What could be improved:** A little division of work so that it doesnt take as much long.
- **Tools used:** git, VS Code, make, flake8, mypy, setuptools / build,
  and a Python virtual environment.

## Resources

- [Maze generation algorithm (Wikipedia)](https://en.wikipedia.org/wiki/Maze_generation_algorithm)
- [Maze generation and solving, Think Labyrinth](https://www.astrolog.org/labyrnth/algrithm.htm)
- [Breadth-first search (Wikipedia)](https://en.wikipedia.org/wiki/Breadth-first_search)
- [Python `random` module](https://docs.python.org/3/library/random.html)
- [Python `collections.deque`](https://docs.python.org/3/library/collections.html#collections.deque)
- [Python `dataclasses`](https://docs.python.org/3/library/dataclasses.html)
- [Python Packaging User Guide: packaging projects](https://packaging.python.org/en/latest/tutorials/packaging-projects/)
- [PEP 8](https://peps.python.org/pep-0008/), [PEP 257](https://peps.python.org/pep-0257/), [PEP 484](https://peps.python.org/pep-0484/)
- [flake8](https://flake8.pycqa.org/) and [mypy](https://mypy.readthedocs.io/)

### Use of AI

AI (Claude) was used for the following tasks:

- Running validators and stress tests on generated mazes.
- Help in drafting this README
- More extensive and depth research of complicated topics


