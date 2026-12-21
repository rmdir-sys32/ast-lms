from io import BytesIO
import unittest

from docx import Document

from app.services.material_documents import InvalidMaterial, extract_chunks, validate_upload


def make_pdf(text: str) -> bytes:
    content_stream = f"BT /F1 12 Tf 72 720 Td ({text}) Tj ET".encode()
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 5 0 R >> >> /Contents 4 0 R >>",
        b"<< /Length " + str(len(content_stream)).encode() + b" >>\nstream\n" + content_stream + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    pdf = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for index, body in enumerate(objects, 1):
        offsets.append(len(pdf))
        pdf.extend(f"{index} 0 obj\n".encode() + body + b"\nendobj\n")
    xref_offset = len(pdf)
    pdf.extend(f"xref\n0 {len(offsets)}\n0000000000 65535 f \n".encode())
    pdf.extend(b"".join(f"{offset:010d} 00000 n \n".encode() for offset in offsets[1:]))
    pdf.extend(
        f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref_offset}\n%%EOF".encode()
    )
    return bytes(pdf)


class MaterialDocumentTests(unittest.TestCase):
    def test_pdf_text_is_extracted_with_page_location(self):
        chunks = extract_chunks("pdf", make_pdf("AST LMS PDF extraction test"))

        self.assertEqual(chunks, [("Page 1", "AST LMS PDF extraction test")])

    def test_docx_paragraphs_and_table_text_are_extracted(self):
        buffer = BytesIO()
        document = Document()
        document.add_paragraph("Course paragraph source")
        table = document.add_table(rows=1, cols=2)
        table.cell(0, 0).text = "Table source"
        table.cell(0, 1).text = "Second cell"
        document.save(buffer)

        chunks = extract_chunks("docx", buffer.getvalue())

        self.assertEqual(chunks[0], ("Paragraph 1", "Course paragraph source"))
        self.assertEqual(chunks[1], ("Table 1, row 1", "Table source Second cell"))

    def test_upload_requires_supported_extension_and_signature(self):
        with self.assertRaisesRegex(InvalidMaterial, "Only PDF and DOCX"):
            validate_upload("notes.txt", b"text")
        with self.assertRaisesRegex(InvalidMaterial, "valid PDF signature"):
            validate_upload("notes.pdf", b"not a pdf")

    def test_upload_rejects_files_over_limit(self):
        with self.assertRaisesRegex(InvalidMaterial, "15 MB"):
            validate_upload("notes.pdf", b"%PDF-" + b"0" * (15 * 1024 * 1024))

    def test_unreadable_document_reports_no_text(self):
        with self.assertRaisesRegex(InvalidMaterial, "No readable text"):
            extract_chunks("pdf", make_pdf(""))


if __name__ == "__main__":
    unittest.main()
