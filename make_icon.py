"""Генератор иконки приложения StockFinder в формате ICO."""

from pathlib import Path
import struct


def build_ico(output_path: Path, size: int = 32) -> None:
    """Генерирует квадратный ICO-файл с эмблемой коробки и сохраняет на диск."""
    output_path.parent.mkdir(parents=True, exist_ok=True)

    bg = (24, 30, 42, 255)
    box_top = (92, 168, 224, 255)
    box_left = (56, 122, 178, 255)
    box_right = (40, 92, 140, 255)
    accent = (116, 210, 160, 255)

    pixels = [[bg for _ in range(size)] for _ in range(size)]

    for i in range(size):
        for j in range(size):
            if i in (2, size - 3) or j in (2, size - 3):
                if 3 <= i <= size - 4 and 3 <= j <= size - 4:
                    pixels[i][j] = (38, 48, 66, 255)

    cx, cy = size // 2, size // 2 + 1
    half = size // 4
    for y in range(cy - half, cy + half):
        for x in range(cx - half, cx + half):
            if 0 <= x < size and 0 <= y < size:
                if y < cy - 2:
                    pixels[y][x] = box_top
                elif x < cx:
                    pixels[y][x] = box_left
                else:
                    pixels[y][x] = box_right

    for y in range(cy + half + 2, min(size - 5, cy + half + 5)):
        for x in range(cx - half, cx + half):
            if 0 <= x < size and 0 <= y < size:
                pixels[y][x] = accent

    row_bytes = size * 4
    xor_size = row_bytes * size
    and_stride = ((size + 31) // 32) * 4
    and_size = and_stride * size

    bih = struct.pack(
        "<IIIHHIIIIII",
        40,
        size,
        size * 2,
        1,
        32,
        0,
        xor_size + and_size,
        0,
        0,
        0,
        0,
    )

    xor_rows = bytearray()
    for y in range(size - 1, -1, -1):
        for x in range(size):
            r, g, b, a = pixels[y][x]
            xor_rows.extend((b, g, r, a))

    bmp_data = bih + bytes(xor_rows) + bytes(and_size)
    ico_header = struct.pack("<HHH", 0, 1, 1)
    dir_entry = struct.pack(
        "<BBBBHHII",
        0 if size >= 256 else size,
        0 if size >= 256 else size,
        0,
        0,
        1,
        32,
        len(bmp_data),
        22,
    )

    output_path.write_bytes(ico_header + dir_entry + bmp_data)


if __name__ == "__main__":
    target = Path(__file__).resolve().parent / "assets" / "stockfinder.ico"
    build_ico(target, size=32)
    print("Иконка готова:", target)
