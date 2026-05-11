from __future__ import annotations

from datetime import date, datetime
from pathlib import Path
from typing import Any

from .models import ParsedDocument, ParsedSection, ParseError

TEXT_EXTENSIONS = {".txt", ".text", ".md"}
PDF_EXTENSIONS = {".pdf"}
EXCEL_EXTENSIONS = {".xlsx", ".xls"}
SUPPORTED_EXTENSIONS = TEXT_EXTENSIONS | PDF_EXTENSIONS | EXCEL_EXTENSIONS


def parse_file(source_path: str | Path) -> ParsedDocument:
    path = Path(source_path)
    suffix = path.suffix.lower()

    if not path.exists():
        raise ParseError(f"文件不存在: {path}")
    if not path.is_file():
        raise ParseError(f"不是普通文件: {path}")
    if suffix not in SUPPORTED_EXTENSIONS:
        supported = ", ".join(sorted(SUPPORTED_EXTENSIONS))
        raise ParseError(f"不支持的文件类型: {suffix or '无扩展名'}，支持类型: {supported}")

    if suffix in TEXT_EXTENSIONS:
        return _parse_text(path)
    if suffix in PDF_EXTENSIONS:
        return _parse_pdf(path)
    if suffix == ".xlsx":
        return _parse_xlsx(path)
    return _parse_xls(path)


def _parse_text(path: Path) -> ParsedDocument:
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        raise ParseError(f"文本编码解析失败: {path}: {exc}") from exc
    except OSError as exc:
        raise ParseError(f"文本读取失败: {path}: {exc}") from exc

    return ParsedDocument(
        source_path=str(path),
        file_type="text",
        title=path.name,
        sections=[ParsedSection(name="内容", kind="text", text=text)],
    )


def _parse_pdf(path: Path) -> ParsedDocument:
    try:
        from pypdf import PdfReader
    except ImportError as exc:
        raise ParseError("PDF 解析依赖未安装: pypdf") from exc

    try:
        reader = PdfReader(str(path))
        if reader.is_encrypted:
            decrypt_result = reader.decrypt("")
            if decrypt_result == 0:
                raise ParseError(f"PDF 文件已加密且无法解析: {path}")

        sections: list[ParsedSection] = []
        for index, page in enumerate(reader.pages, start=1):
            try:
                text = page.extract_text() or ""
            except Exception as exc:  # pypdf may raise several parser-specific errors.
                raise ParseError(f"PDF 第 {index} 页解析失败: {path}: {exc}") from exc
            sections.append(ParsedSection(name=f"第 {index} 页", kind="text", text=text.strip()))
    except ParseError:
        raise
    except Exception as exc:
        raise ParseError(f"PDF 解析失败: {path}: {exc}") from exc

    if not sections:
        sections.append(ParsedSection(name="PDF", kind="text", text=""))

    return ParsedDocument(
        source_path=str(path),
        file_type="pdf",
        title=path.name,
        sections=sections,
    )


def _parse_xlsx(path: Path) -> ParsedDocument:
    try:
        from openpyxl import load_workbook
    except ImportError as exc:
        raise ParseError("Excel 解析依赖未安装: openpyxl") from exc

    workbook = None
    try:
        workbook = load_workbook(path, read_only=True, data_only=True)
        sections = []
        for sheet_name in workbook.sheetnames:
            worksheet = workbook[sheet_name]
            rows = [[_cell_to_text(cell) for cell in row] for row in worksheet.iter_rows(values_only=True)]
            sections.append(ParsedSection(name=sheet_name, kind="table", rows=rows))
    except Exception as exc:
        raise ParseError(f"Excel 解析失败: {path}: {exc}") from exc
    finally:
        if workbook is not None:
            workbook.close()

    return ParsedDocument(
        source_path=str(path),
        file_type="excel",
        title=path.name,
        sections=sections,
    )


def _parse_xls(path: Path) -> ParsedDocument:
    try:
        import xlrd
    except ImportError as exc:
        raise ParseError("Excel 解析依赖未安装: xlrd") from exc

    try:
        workbook = xlrd.open_workbook(str(path))
        sections = []
        for sheet in workbook.sheets():
            rows = []
            for row_index in range(sheet.nrows):
                row = [_cell_to_text(sheet.cell_value(row_index, col_index)) for col_index in range(sheet.ncols)]
                rows.append(row)
            sections.append(ParsedSection(name=sheet.name, kind="table", rows=rows))
    except Exception as exc:
        raise ParseError(f"Excel 解析失败: {path}: {exc}") from exc

    return ParsedDocument(
        source_path=str(path),
        file_type="excel",
        title=path.name,
        sections=sections,
    )


def _cell_to_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, datetime):
        return value.isoformat(sep=" ")
    if isinstance(value, date):
        return value.isoformat()
    return str(value)
