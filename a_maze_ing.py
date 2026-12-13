"""Main entry point for the A-Maze-ing maze generator CLI."""

from dataclasses import dataclass
import os
import random
import sys
from typing import Optional

# Allow running directly from repository root before pip install
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from mazegen import MazeGenerator  # noqa: E402

WALL_COLORS: list[tuple[str, str]] = [
    ("Cyan", "\033[96m"),
    ("Yellow", "\033[93m"),
    ("Green", "\033[92m"),
    ("Magenta", "\033[95m"),
    ("White", "\033[97m"),
]
RESET: str = "\033[0m"
PATH_COLOR: str = "\033[94m"
ENTRY_COLOR: str = "\033[92m"
EXIT_COLOR: str = "\033[91m"
BLOCK_COLOR: str = "\033[100m"


@dataclass(frozen=True)
class MazeConfig:
    """Validated configuration values loaded from config.txt."""

    width: int
    height: int
    entry: tuple[int, int]
    exit_pos: tuple[int, int]
    output_file: str
    perfect: bool
    seed: Optional[int]


def parse_coords(raw_value: str, key_name: str) -> tuple[int, int]:
    """Parse an 'x,y' coordinate string into a tuple of two ints."""
    parts: list[str] = raw_value.split(",")
    if len(parts) != 2:
        raise ValueError(f"{key_name} must be formatted as 'x,y'.")
    try:
        x_val: int = int(parts[0].strip())
        y_val: int = int(parts[1].strip())
    except ValueError as err:
        raise ValueError(
            f"{key_name} coordinates must be integers."
        ) from err
    return (x_val, y_val)


def parse_bool(raw_value: str, key_name: str) -> bool:
    """Parse 'True' or 'False' strictly from a config string."""
    cleaned: str = raw_value.strip()
    if cleaned == "True":
        return True
    if cleaned == "False":
        return False
    raise ValueError(f"{key_name} must be 'True' or 'False'.")


def load_config(filepath: str) -> MazeConfig:
    """Read and validate KEY=VALUE pairs from the configuration file."""
    raw_entries: dict[str, str] = {}
    with open(filepath, "r", encoding="utf-8") as handle:
        for line_num, raw_line in enumerate(handle, start=1):
            line: str = raw_line.strip()
            if not line or line.startswith("#"):
                continue
            if "=" not in line:
                raise ValueError(
                    f"Line {line_num}: expected KEY=VALUE syntax."
                )
            key, value = line.split("=", 1)
            key = key.strip().upper()
            value = value.strip()
            if not key or not value:
                raise ValueError(f"Line {line_num}: empty key or value.")
            raw_entries[key] = value

    required: list[str] = [
        "WIDTH",
        "HEIGHT",
        "ENTRY",
        "EXIT",
        "OUTPUT_FILE",
        "PERFECT",
    ]
    for req_key in required:
        if req_key not in raw_entries:
            raise ValueError(f"Missing mandatory key: {req_key}")

    try:
        width: int = int(raw_entries["WIDTH"])
        height: int = int(raw_entries["HEIGHT"])
    except ValueError as err:
        raise ValueError("WIDTH and HEIGHT must be integers.") from err

    entry: tuple[int, int] = parse_coords(raw_entries["ENTRY"], "ENTRY")
    exit_pos: tuple[int, int] = parse_coords(raw_entries["EXIT"], "EXIT")
    perfect: bool = parse_bool(raw_entries["PERFECT"], "PERFECT")
    output_file: str = raw_entries["OUTPUT_FILE"]

    seed: Optional[int] = None
    if "SEED" in raw_entries:
        try:
            seed = int(raw_entries["SEED"])
        except ValueError as err:
            raise ValueError("SEED must be an integer.") from err

    return MazeConfig(
        width=width,
        height=height,
        entry=entry,
        exit_pos=exit_pos,
        output_file=output_file,
        perfect=perfect,
        seed=seed,
    )


def write_output_file(generator: MazeGenerator, filepath: str) -> None:
    """Write hex wall rows, entry, exit, and shortest path to disk."""
    path_str: str = generator.get_shortest_path()
    ex, ey = generator.entry
    xx, xy = generator.exit_pos
    with open(filepath, "w", encoding="utf-8") as handle:
        for row_line in generator.to_hex_lines():
            handle.write(f"{row_line}\n")
        handle.write("\n")
        handle.write(f"{ex},{ey}\n")
        handle.write(f"{xx},{xy}\n")
        handle.write(f"{path_str}\n")


def compute_path_cells(
    entry: tuple[int, int], path_str: str
) -> set[tuple[int, int]]:
    """Return the set of (x, y) coordinates visited by path_str."""
    cx, cy = entry
    visited: set[tuple[int, int]] = {(cx, cy)}
    deltas: dict[str, tuple[int, int]] = {
        "N": (0, -1),
        "E": (1, 0),
        "S": (0, 1),
        "W": (-1, 0),
    }
    for move in path_str:
        dx, dy = deltas[move]
        cx += dx
        cy += dy
        visited.add((cx, cy))
    return visited


def render_maze(
    generator: MazeGenerator, show_path: bool, color_code: str
) -> None:
    """Render the maze in the terminal using ASCII walls and ANSI colors."""
    path_cells: set[tuple[int, int]] = set()
    if show_path:
        path_cells = compute_path_cells(
            generator.entry, generator.get_shortest_path()
        )

    wall_h: str = f"{color_code}---{RESET}"
    wall_v: str = f"{color_code}|{RESET}"
    corner: str = f"{color_code}+{RESET}"

    for y in range(generator.height):
        top_parts: list[str] = []
        for x in range(generator.width):
            top_parts.append(corner)
            if (generator.grid[y][x] & 1) != 0:
                top_parts.append(wall_h)
            else:
                top_parts.append("   ")
        top_parts.append(corner)
        print("".join(top_parts))

        mid_parts: list[str] = []
        for x in range(generator.width):
            if (generator.grid[y][x] & 8) != 0:
                mid_parts.append(wall_v)
            else:
                mid_parts.append(" ")
            mid_parts.append(_format_cell(generator, (x, y), path_cells))
        if (generator.grid[y][generator.width - 1] & 2) != 0:
            mid_parts.append(wall_v)
        else:
            mid_parts.append(" ")
        print("".join(mid_parts))

    bot_parts: list[str] = []
    last_y: int = generator.height - 1
    for x in range(generator.width):
        bot_parts.append(corner)
        if (generator.grid[last_y][x] & 4) != 0:
            bot_parts.append(wall_h)
        else:
            bot_parts.append("   ")
    bot_parts.append(corner)
    print("".join(bot_parts))


def _format_cell(
    generator: MazeGenerator,
    pos: tuple[int, int],
    path_cells: set[tuple[int, int]],
) -> str:
    """Return a 3-character colored string representing a single cell."""
    if pos == generator.entry:
        return f"{ENTRY_COLOR} E {RESET}"
    if pos == generator.exit_pos:
        return f"{EXIT_COLOR} X {RESET}"
    if pos in generator.blocked_cells:
        return f"{BLOCK_COLOR}   {RESET}"
    if pos in path_cells:
        return f"{PATH_COLOR} * {RESET}"
    return "   "


def interactive_loop(generator: MazeGenerator, output_file: str) -> None:
    """Run the interactive terminal loop required by Chapter V."""
    show_path: bool = False
    color_idx: int = 0

    while True:
        color_name, color_code = WALL_COLORS[color_idx]
        print("\n=== A-Maze-ing ===")
        render_maze(generator, show_path, color_code)
        print(f"Wall color: {color_name} | Seed: {generator.seed}")
        print("1. Re-generate a new maze")
        print("2. Show/Hide the shortest path")
        print("3. Rotate the wall colours")
        print("4. Quit")
        try:
            choice: str = input("Choice? (1-4): ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nExiting.")
            return

        if choice == "1":
            new_seed: int = random.randint(0, 999999)
            generator.set_seed(new_seed)
            generator.generate()
            try:
                write_output_file(generator, output_file)
            except OSError as err:
                print(f"Error writing output file: {err}", file=sys.stderr)
        elif choice == "2":
            show_path = not show_path
        elif choice == "3":
            color_idx = (color_idx + 1) % len(WALL_COLORS)
        elif choice == "4":
            print("Goodbye!")
            return
        else:
            print("Invalid choice. Please enter a number from 1 to 4.")


def main() -> None:
    """Parse CLI arguments, generate the maze, and launch display."""
    if len(sys.argv) != 2:
        print(
            "Usage: python3 a_maze_ing.py config.txt",
            file=sys.stderr,
        )
        sys.exit(1)

    config_path: str = sys.argv[1]
    try:
        cfg: MazeConfig = load_config(config_path)
        generator = MazeGenerator(
            width=cfg.width,
            height=cfg.height,
            entry=cfg.entry,
            exit_pos=cfg.exit_pos,
            perfect=cfg.perfect,
            seed=cfg.seed,
        )
        if generator.pattern_omitted:
            print(
                "Error: Maze size is too small for the '42' pattern; "
                "pattern omitted.",
                file=sys.stderr,
            )
        write_output_file(generator, cfg.output_file)
        interactive_loop(generator, cfg.output_file)
    except (OSError, ValueError) as err:
        print(f"Error: {err}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
