"""Build every asset lane.

    python art/build.py             all lanes
    python art/build.py pieces_a    one lane
    python art/build.py pawn        every registered name containing "pawn"

Lane ownership (never write another lane's files):
    pieces_a -> art/lanes/pieces_a.py  assets/pieces/  pawn, rook, knight
    pieces_b -> art/lanes/pieces_b.py  assets/pieces/  bishop, queen, king
    board    -> art/lanes/board.py     assets/board/   tiles, frame, room, props
    ui       -> art/lanes/ui.py        assets/ui/      logo, panels, icons, fx
"""

from __future__ import annotations

import importlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "lib"))

from registry import REGISTRY  # noqa: E402

LANES = ("pieces_a", "pieces_b", "board", "ui")


def _load_lanes(only: str | None) -> None:
    names = LANES if only is None or only not in LANES else (only,)
    for lane in names:
        importlib.import_module(f"lanes.{lane}")


def main(only: str | None = None) -> int:
    _load_lanes(only)
    keys = [k for k in REGISTRY if only is None or only in LANES or only in k]
    if not keys:
        print(f"nothing matched {only!r}")
        return 1
    for key in keys:
        fn, options = REGISTRY[key]
        result = fn()
        folder = ROOT / "assets" / Path(key).parent
        want_tres = bool(result.tags)
        written = result.save(
            folder,
            sprite_frames=want_tres,
            res_prefix=f"res://assets/{Path(key).parent.as_posix()}",
            **options,
        )
        print(f"{key}: {written['png']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1] if len(sys.argv) > 1 else None))
