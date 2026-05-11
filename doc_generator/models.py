from __future__ import annotations

from dataclasses import dataclass, field


class DocumentToolError(Exception):
    """Base error for predictable document tool failures."""


class ParseError(DocumentToolError):
    """Raised when an input file cannot be parsed."""


class ReportWriteError(DocumentToolError):
    """Raised when the output report cannot be written."""


@dataclass(frozen=True)
class ParsedSection:
    name: str
    kind: str = "text"
    text: str = ""
    rows: list[list[str]] = field(default_factory=list)


@dataclass(frozen=True)
class ParsedDocument:
    source_path: str
    file_type: str
    title: str
    sections: list[ParsedSection]
