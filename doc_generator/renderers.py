from __future__ import annotations

from pathlib import Path
from typing import Iterable, Sequence

from .models import ParsedDocument, ParsedSection, ReportWriteError


def write_report(output_path: str | Path, documents: Iterable[ParsedDocument], errors: Sequence[str]) -> Path:
    path = Path(output_path)
    documents = list(documents)

    if path.suffix.lower() == ".txt":
        content = render_text(documents, errors)
    else:
        content = render_markdown(documents, errors)

    try:
        if path.parent != Path("."):
            path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    except OSError as exc:
        raise ReportWriteError(f"说明文档写入失败: {path}: {exc}") from exc

    return path


def render_markdown(documents: Sequence[ParsedDocument], errors: Sequence[str]) -> str:
    lines = [
        "# 文件解析说明文档",
        "",
        f"- 成功解析文件数：{len(documents)}",
        f"- 失败文件数：{len(errors)}",
        "",
    ]

    if documents:
        lines.extend(["## 解析内容", ""])
        for document in documents:
            lines.extend(
                [
                    f"### 文件：{_escape_inline(document.title)}",
                    "",
                    f"- 路径：`{_escape_inline(document.source_path)}`",
                    f"- 类型：{_escape_inline(document.file_type)}",
                    f"- 区块数：{len(document.sections)}",
                    "",
                ]
            )
            for section in document.sections:
                lines.extend(_render_section_markdown(section))

    if errors:
        lines.extend(["## 错误信息", ""])
        for error in errors:
            lines.append(f"- {error}")
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def render_text(documents: Sequence[ParsedDocument], errors: Sequence[str]) -> str:
    lines = [
        "文件解析说明文档",
        f"成功解析文件数: {len(documents)}",
        f"失败文件数: {len(errors)}",
        "",
    ]

    for document in documents:
        lines.extend(
            [
                f"文件: {document.title}",
                f"路径: {document.source_path}",
                f"类型: {document.file_type}",
                f"区块数: {len(document.sections)}",
                "",
            ]
        )
        for section in document.sections:
            lines.append(f"区块: {section.name}")
            if section.kind == "table":
                lines.extend(_render_table_text(section))
            else:
                lines.append(section.text if section.text else "无可提取文本")
            lines.append("")

    if errors:
        lines.append("错误信息:")
        for error in errors:
            lines.append(f"- {error}")
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def _render_section_markdown(section: ParsedSection) -> list[str]:
    lines = [f"#### 区块：{_escape_inline(section.name)}", ""]

    if section.kind == "table":
        row_count = len(section.rows)
        col_count = max((len(row) for row in section.rows), default=0)
        lines.extend([f"- 行数：{row_count}", f"- 列数：{col_count}", ""])
        if section.rows:
            lines.extend(_rows_to_markdown_table(section.rows))
        else:
            lines.append("_空工作表_")
        lines.append("")
        return lines

    lines.extend([f"- 字符数：{len(section.text)}", ""])
    if section.text:
        lines.append(_safe_code_block(section.text))
    else:
        lines.append("_无可提取文本_")
    lines.append("")
    return lines


def _render_table_text(section: ParsedSection) -> list[str]:
    row_count = len(section.rows)
    col_count = max((len(row) for row in section.rows), default=0)
    lines = [f"行数: {row_count}", f"列数: {col_count}"]
    if not section.rows:
        lines.append("空工作表")
        return lines

    for row in section.rows:
        padded = row + [""] * (col_count - len(row))
        lines.append("\t".join(padded))
    return lines


def _rows_to_markdown_table(rows: Sequence[Sequence[str]]) -> list[str]:
    col_count = max((len(row) for row in rows), default=0)
    headers = [f"列{i}" for i in range(1, col_count + 1)]
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join(["---"] * col_count) + " |",
    ]
    for row in rows:
        padded = list(row) + [""] * (col_count - len(row))
        lines.append("| " + " | ".join(_escape_table_cell(cell) for cell in padded) + " |")
    return lines


def _safe_code_block(text: str) -> str:
    fence = "```"
    while fence in text:
        fence += "`"
    return f"{fence}\n{text}\n{fence}"


def _escape_inline(text: str) -> str:
    return text.replace("`", "\\`")


def _escape_table_cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\r\n", "<br>").replace("\n", "<br>").replace("\r", "<br>")
