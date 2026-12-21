import unittest

from app.services.extractor import extract_document_sync


class ExtractorTests(unittest.TestCase):
    def test_text_files_are_normalized_and_split_at_configured_limit(self):
        chunks = extract_document_sync("lesson.txt", b"  alpha   beta\n\ngamma delta  ", max_chars=10)

        self.assertTrue(chunks)
        self.assertTrue(all(len(chunk.text) <= 10 for chunk in chunks))
        self.assertEqual(" ".join(chunk.text for chunk in chunks), "alpha beta gamma delta")

    def test_unsupported_extension_and_empty_text_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "Only PDF, DOCX, and TXT"):
            extract_document_sync("lesson.md", b"text")
        with self.assertRaisesRegex(ValueError, "No readable text"):
            extract_document_sync("lesson.txt", b" \n\t ")


if __name__ == "__main__":
    unittest.main()
