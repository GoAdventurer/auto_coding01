from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from openpyxl import Workbook

from doc_generator.cli import main
from doc_generator.parsers import parse_file


class DocGeneratorTests(unittest.TestCase):
    def test_text_file_generates_markdown_report(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            input_path = root / "sample.txt"
            output_path = root / "report.md"
            input_path.write_text("Hello text\n第二行", encoding="utf-8")

            exit_code = main([str(input_path), "-o", str(output_path)])

            self.assertEqual(exit_code, 0)
            report = output_path.read_text(encoding="utf-8")
            self.assertIn("Hello text", report)
            self.assertIn("第二行", report)

    def test_pdf_file_extracts_text(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            pdf_path = Path(temp_dir) / "sample.pdf"
            _write_minimal_pdf(pdf_path, "Hello PDF")

            document = parse_file(pdf_path)

            self.assertEqual(document.file_type, "pdf")
            extracted_text = "\n".join(section.text for section in document.sections)
            self.assertIn("Hello PDF", extracted_text)

    def test_excel_file_reads_multiple_sheets(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            excel_path = root / "sample.xlsx"
            output_path = root / "excel_report.md"
            workbook = Workbook()
            sheet = workbook.active
            sheet.title = "Users"
            sheet.append(["name", "age"])
            sheet.append(["Alice", 30])
            second_sheet = workbook.create_sheet("Notes")
            second_sheet.append(["note"])
            second_sheet.append(["ready"])
            workbook.save(excel_path)
            workbook.close()

            exit_code = main([str(excel_path), "-o", str(output_path)])

            self.assertEqual(exit_code, 0)
            report = output_path.read_text(encoding="utf-8")
            self.assertIn("Users", report)
            self.assertIn("Alice", report)
            self.assertIn("Notes", report)
            self.assertIn("ready", report)

    def test_unsupported_type_writes_error_report_without_crashing(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            input_path = root / "sample.bin"
            output_path = root / "report.md"
            input_path.write_bytes(b"binary")

            exit_code = main([str(input_path), "-o", str(output_path)])

            self.assertEqual(exit_code, 1)
            report = output_path.read_text(encoding="utf-8")
            self.assertIn("不支持的文件类型", report)

    def test_damaged_pdf_writes_error_report_without_crashing(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            input_path = root / "broken.pdf"
            output_path = root / "report.md"
            input_path.write_text("not a pdf", encoding="utf-8")

            exit_code = main([str(input_path), "-o", str(output_path)])

            self.assertEqual(exit_code, 1)
            report = output_path.read_text(encoding="utf-8")
            self.assertIn("PDF 解析失败", report)

    def test_txt_output_can_be_written(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            input_path = root / "sample.text"
            output_path = root / "report.txt"
            input_path.write_text("plain report", encoding="utf-8")

            exit_code = main([str(input_path), "-o", str(output_path)])

            self.assertEqual(exit_code, 0)
            report = output_path.read_text(encoding="utf-8")
            self.assertIn("文件解析说明文档", report)
            self.assertIn("plain report", report)


def _write_minimal_pdf(path: Path, text: str) -> None:
    escaped_text = text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    stream = f"BT\n/F1 24 Tf\n100 700 Td\n({escaped_text}) Tj\nET\n".encode("utf-8")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /Resources << /Font << /F1 4 0 R >> >> /MediaBox [0 0 612 792] /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        b"<< /Length " + str(len(stream)).encode("ascii") + b" >>\nstream\n" + stream + b"endstream",
    ]

    pdf = b"%PDF-1.4\n"
    offsets = []
    for index, obj in enumerate(objects, start=1):
        offsets.append(len(pdf))
        pdf += f"{index} 0 obj\n".encode("ascii") + obj + b"\nendobj\n"

    xref_offset = len(pdf)
    pdf += f"xref\n0 {len(objects) + 1}\n".encode("ascii")
    pdf += b"0000000000 65535 f \n"
    for offset in offsets:
        pdf += f"{offset:010d} 00000 n \n".encode("ascii")
    pdf += f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_offset}\n%%EOF\n".encode("ascii")

    path.write_bytes(pdf)


if __name__ == "__main__":
    unittest.main()
