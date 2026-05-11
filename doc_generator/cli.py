from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence

from .models import ParseError, ReportWriteError
from .parsers import parse_file
from .renderers import write_report


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="doc_generator",
        description="解析文本、PDF、Excel 文件并生成 Markdown 或 TXT 说明文档。",
    )
    parser.add_argument(
        "inputs",
        nargs="+",
        help="待解析的输入文件路径，支持 .txt/.text/.md/.pdf/.xlsx/.xls。",
    )
    parser.add_argument(
        "-o",
        "--output",
        default="generated_document.md",
        help="输出说明文档路径，扩展名为 .txt 时生成纯文本，否则生成 Markdown。",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    documents = []
    errors = []

    for input_path in args.inputs:
        try:
            documents.append(parse_file(input_path))
        except ParseError as exc:
            message = str(exc)
            errors.append(message)
            print(f"解析失败: {message}", file=sys.stderr)

    try:
        write_report(args.output, documents, errors)
    except ReportWriteError as exc:
        print(f"输出失败: {exc}", file=sys.stderr)
        return 2

    if errors:
        print(f"已生成说明文档（包含错误信息）: {args.output}", file=sys.stderr)
        return 1

    print(f"已生成说明文档: {args.output}")
    return 0
