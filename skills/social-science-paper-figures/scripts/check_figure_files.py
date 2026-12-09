"""Check filenames, page sizes, and TIFF properties for one figure package."""

import argparse
import math
import re
from pathlib import Path
from xml.etree import ElementTree


SIZE_TOLERANCE_MM = 0.05  # Allow format serialization and pixel rounding.
SVG_MM_PER_UNIT = {"mm": 1, "cm": 10, "in": 25.4, "pt": 25.4 / 72,
                   "pc": 25.4 / 6, "px": 25.4 / 96, "": 25.4 / 96}


def pdf_size(path):
    from pypdf import PdfReader
    from pypdf.errors import PyPdfError

    try:
        reader = PdfReader(path)
        if len(reader.pages) != 1:
            raise ValueError("PDF 须为单页")
        page = reader.pages[0]
        mm_per_unit = 25.4 / 72 * float(page.get("/UserUnit", 1))
        width = float(page.mediabox.width) * mm_per_unit
        height = float(page.mediabox.height) * mm_per_unit
        crop_width = float(page.cropbox.width) * mm_per_unit
        crop_height = float(page.cropbox.height) * mm_per_unit
        if max(abs(crop_width - width), abs(crop_height - height)) > SIZE_TOLERANCE_MM:
            raise ValueError("PDF 裁切框尺寸与页面尺寸不一致")
        return (height, width) if page.rotation % 180 else (width, height)
    except PyPdfError as error:
        raise ValueError(f"无法读取 PDF：{error}") from error


def svg_size(path):
    try:
        root = ElementTree.parse(path).getroot()
    except ElementTree.ParseError as error:
        raise ValueError(f"无法读取 SVG：{error}") from error
    if root.tag != "{http://www.w3.org/2000/svg}svg":
        raise ValueError("根元素须为 SVG")

    sizes = []
    for attribute in ("width", "height"):
        length = root.get(attribute, "").strip()
        match = re.fullmatch(r"(\d+(?:\.\d*)?|\.\d+)(mm|cm|in|pt|pc|px)?", length)
        if not match:
            raise ValueError(f"{attribute} 须使用可换算为毫米的固定长度")
        number, unit = match.groups()
        sizes.append(float(number) * SVG_MM_PER_UNIT[unit or ""])
    return tuple(sizes)


def check_tiff(path, width):
    from PIL import Image

    errors = []
    with Image.open(path) as image:
        if image.format != "TIFF":
            return ["文件内容须为 TIFF"]

        tags = image.tag_v2
        rgb_8_bit = image.mode == "RGB" and tags.get(258) == (8, 8, 8)
        if not rgb_8_bit or tags.get(338):
            errors.append("须为 RGB、8 位/通道且无额外通道")
        if tags.get(259) != 5:
            errors.append("须采用 LZW 压缩")
        if image.n_frames != 1:
            errors.append("须为单页 TIFF，不能含多帧")

        unit = tags.get(296, 2)
        ppi_factor = {2: 1, 3: 2.54}.get(unit)
        resolution = (tags.get(282, 0), tags.get(283, 0))
        if ppi_factor is None or any(abs(float(value) * ppi_factor - 300) > 0.01
                                     for value in resolution):
            errors.append("水平与垂直分辨率均须为 300 ppi")

        expected_pixels = {70: 827, 140: 1654}[width]
        if image.width != expected_pixels:
            errors.append(f"宽度须为 {expected_pixels} 像素，实际为 {image.width}")
        if image.height * 25.4 / 300 > 160 + SIZE_TOLERANCE_MM:
            errors.append("按 300 ppi 换算的成品高度超过 160 mm")
    return errors


def check_vector_sizes(files, width):
    dimensions = {}
    errors = []
    for extension, read_size in ((".pdf", pdf_size), (".svg", svg_size)):
        path = files[extension]
        if not path.is_file() or not path.stat().st_size:
            continue
        try:
            actual_width, height = read_size(path)
        except (OSError, ImportError, ValueError) as error:
            errors.append(f"{path.name}：{error}")
            continue
        if not (math.isfinite(actual_width) and math.isfinite(height)):
            errors.append(f"{path.name}：图面尺寸须为有限数值")
            continue
        dimensions[extension] = (actual_width, height)
        if abs(actual_width - width) > SIZE_TOLERANCE_MM:
            errors.append(f"{path.name}：图面宽度为 {actual_width:.3f} mm，要求 {width} mm")
        if not 0 < height <= 160 + SIZE_TOLERANCE_MM:
            errors.append(f"{path.name}：图面高度 {height:.3f} mm 超出允许范围")

    if len(dimensions) == 2 and any(abs(pdf - svg) > SIZE_TOLERANCE_MM
                                    for pdf, svg in zip(dimensions[".pdf"], dimensions[".svg"])):
        errors.append("PDF 与 SVG 的成品尺寸不一致")
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="图件目录")
    parser.add_argument("figure", help="图号，如 图1 或 Figure1")
    parser.add_argument("--kind", choices=("vector", "photo"), required=True,
                        help="vector 用于数据图或示意图，photo 用于照片")
    parser.add_argument("--width", type=int, choices=(70, 140), required=True,
                        help="成品宽度（mm）")
    args = parser.parse_args()
    if not re.fullmatch(r"(?:图|Figure)[1-9][0-9]*", args.figure):
        parser.error("图号格式须为 图N 或 FigureN，N 为正整数")
    if not args.directory.is_dir():
        parser.error(f"目录不存在：{args.directory}")

    extensions = (".pdf", ".svg", ".txt") if args.kind == "vector" else (".tif", ".txt")
    files = {ext: args.directory / f"{args.figure}{ext}" for ext in extensions}
    errors = [f"文件缺失或为空：{path.name}" for path in files.values()
              if not path.is_file() or not path.stat().st_size]
    scripts = [args.directory / f"{args.figure}{ext}" for ext in (".py", ".R")]
    present_scripts = [path for path in scripts if path.is_file()]
    if len(present_scripts) != 1 or not present_scripts[0].stat().st_size:
        errors.append("须附一份非空的同名 .py 或 .R 脚本")

    if args.kind == "vector":
        errors.extend(check_vector_sizes(files, args.width))
    else:
        photo = files[".tif"]
        if photo.is_file() and photo.stat().st_size:
            try:
                errors.extend(check_tiff(photo, args.width))
            except (OSError, ImportError, ValueError) as error:
                errors.append(f"{photo.name}：{error}")

    if errors:
        for error in errors:
            print(f"不通过：{error}")
        return 1
    print(f"通过：{args.figure} 的文件命名、成品尺寸和适用的 TIFF 属性符合检查项。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
