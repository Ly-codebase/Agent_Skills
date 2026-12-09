"""Read the fixed palette colors from the bundled palette reference."""

import argparse
import json
import re
from pathlib import Path


PALETTE_REFERENCE = Path(__file__).resolve().parents[1] / "references" / "palettes.md"
PALETTE_SIZES = dict(zip("双三四五六七八九", range(2, 10)))
PALETTE_LINE = re.compile(r"^([双三四五六七八九]色-\d+(?:-[^：]+)?)：(.+)$")
HEX_COLOR = re.compile(r"`(#[0-9A-F]{6})`")


def read_palettes():
    palettes = {}
    for line in PALETTE_REFERENCE.read_text(encoding="utf-8").splitlines():
        match = PALETTE_LINE.fullmatch(line)
        if match:
            palette_id, entries = match.groups()
            rows = [HEX_COLOR.findall(row) for row in entries.split("；")]
            if palette_id in palettes or not all(rows):
                raise ValueError(f"色板条目有误：{palette_id}")
            palettes[palette_id] = rows
    if not palettes:
        raise ValueError(f"参考文件中未找到色板：{PALETTE_REFERENCE}")
    return palettes


def resolve_palette(palette_id, rows, row_number):
    size = PALETTE_SIZES[palette_id[0]]
    if all(len(row) == size for row in rows):
        if row_number is None and len(rows) > 1:
            raise ValueError(f"{palette_id} 有 {len(rows)} 行可选，使用 --row 指定一行")
        row_number = 1 if row_number is None else row_number
        if not 1 <= row_number <= len(rows):
            raise ValueError(f"--row 须在 1 至 {len(rows)} 之间")
        return rows[row_number - 1]

    if row_number is not None:
        raise ValueError(f"{palette_id} 按多行共同组成色板，此处不能指定 --row")
    if sum(map(len, rows)) == size:
        return [color for row in rows for color in row]
    if len(rows) == size and all(len(row) == 2 for row in rows):
        return [row[0] for row in rows]
    raise ValueError(f"{palette_id} 的色值行数与多行色板取色规则不符")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("palette", help="完整色板编号，如 四色-5-渐变")
    parser.add_argument("--row", type=int, help="多行备选时所选行，从 1 开始")
    args = parser.parse_args()

    try:
        palettes = read_palettes()
        if args.palette not in palettes:
            raise ValueError(f"未收录的色板编号：{args.palette}")
        colors = resolve_palette(args.palette, palettes[args.palette], args.row)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(colors))


if __name__ == "__main__":
    main()
