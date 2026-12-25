# -*- coding: utf-8 -*-
"""合并多个 PDF 文件。

依赖：
    pip install pypdf

用法：
    python merge_pdf.py a.pdf b.pdf c.pdf -o 合并结果.pdf
    python merge_pdf.py --dir ./pdfs -o 合并结果.pdf
    python merge_pdf.py
        不带参数时，按文件名合并脚本所在目录下的全部 PDF。
"""

import argparse
import re
import sys
from pathlib import Path


def natural_key(path):
    """按文件名中的数字做自然排序，使 1、2、10 的顺序正确。"""
    parts = re.split(r"(\d+)", path.name)
    return [int(part) if part.isdigit() else part.lower() for part in parts]


def collect_pdfs(files, directory):
    """收集待合并的 PDF，并按文件名自然排序。"""
    pdfs = []

    if directory is not None:
        folder = Path(directory).expanduser().resolve()
        if not folder.is_dir():
            raise FileNotFoundError(f"目录不存在：{folder}")
        pdfs.extend(path for path in folder.iterdir() if path.is_file() and path.suffix.lower() == ".pdf")

    for item in files:
        path = Path(item).expanduser().resolve()
        if not path.is_file():
            raise FileNotFoundError(f"文件不存在：{path}")
        if path.suffix.lower() != ".pdf":
            raise ValueError(f"不是 PDF 文件：{path}")
        pdfs.append(path)

    if not files and directory is None:
        folder = Path(__file__).resolve().parent
        pdfs.extend(path for path in folder.iterdir() if path.is_file() and path.suffix.lower() == ".pdf")

    unique = []
    seen = set()
    for path in sorted(pdfs, key=natural_key):
        key = str(path).lower()
        if key not in seen:
            seen.add(key)
            unique.append(path)
    return unique


def merge_pdfs(pdfs, output):
    """按给定顺序合并 PDF，并写入输出文件。"""
    try:
        from pypdf import PdfReader, PdfWriter
    except ImportError:
        print("缺少依赖 pypdf，请先执行：pip install pypdf", file=sys.stderr)
        return 1

    output = Path(output).expanduser().resolve()
    sources = [path for path in pdfs if path != output]
    if len(sources) < 2:
        print("至少需要 2 个 PDF 才能合并。", file=sys.stderr)
        if sources:
            print(f"当前只找到：{sources[0]}", file=sys.stderr)
        return 1

    writer = PdfWriter()
    total_pages = 0

    for path in sources:
        reader = PdfReader(str(path))
        if reader.is_encrypted:
            # 空密码的文件可以解开；有密码则跳过并提示。
            if reader.decrypt("") == 0:
                print(f"已跳过加密文件：{path}", file=sys.stderr)
                continue
        page_count = len(reader.pages)
        for page in reader.pages:
            writer.add_page(page)
        total_pages += page_count
        print(f"已加入 {path.name}（{page_count} 页）")

    if total_pages == 0:
        print("没有可合并的页面。", file=sys.stderr)
        return 1

    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("wb") as handle:
        writer.write(handle)

    print(f"合并完成：{output}")
    print(f"共 {len(sources)} 个文件，{total_pages} 页")
    return 0


def build_parser():
    parser = argparse.ArgumentParser(description="按顺序合并多个 PDF 文件。")
    parser.add_argument("files", nargs="*", help="要合并的 PDF。只传文件时按传入顺序合并")
    parser.add_argument("--dir", dest="directory", help="合并该目录下的全部 PDF，按文件名自然排序")
    parser.add_argument("-o", "--output", default="合并结果.pdf", help="输出文件，默认：合并结果.pdf")
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        pdfs = collect_pdfs(args.files, args.directory)
    except (FileNotFoundError, ValueError) as error:
        print(error, file=sys.stderr)
        return 1

    if not pdfs:
        print("没有找到 PDF 文件。", file=sys.stderr)
        print("示例：python merge_pdf.py a.pdf b.pdf -o 合并结果.pdf", file=sys.stderr)
        return 1

    # 显式传入文件时保留用户给定的顺序；只扫目录时使用自然排序结果。
    if args.files and args.directory is None:
        ordered = []
        seen = set()
        for item in args.files:
            path = Path(item).expanduser().resolve()
            key = str(path).lower()
            if key not in seen:
                seen.add(key)
                ordered.append(path)
        pdfs = ordered

    output = Path(args.output)
    if not output.is_absolute():
        output = Path.cwd() / output
    return merge_pdfs(pdfs, output)


if __name__ == "__main__":
    sys.exit(main())
