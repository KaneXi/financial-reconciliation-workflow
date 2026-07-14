import tempfile
import unittest
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from src.common.privacy import scan_repository


class PrivacyScannerTests(unittest.TestCase):
    def test_clean_english_directory_passes(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "safe.txt").write_text("Synthetic content only.\n", encoding="utf-8")
            self.assertEqual(scan_repository(root), [])
            self.assertEqual(scan_repository(root, english_only=True), [])

    def test_chinese_unicode_is_blocking(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "unsafe.txt").write_text("prefix " + chr(0x4E00), encoding="utf-8")
            findings = scan_repository(root)
            self.assertTrue(any(finding.rule == "chinese_unicode" for finding in findings))

    def test_absolute_path_is_blocking(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            unsafe_path = "/" + "Users/example/private"
            (root / "unsafe.txt").write_text(unsafe_path, encoding="utf-8")
            findings = scan_repository(root)
            self.assertTrue(any(finding.rule == "absolute_macos_path" for finding in findings))

    def test_iso_date_is_not_a_phone_number(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "safe.txt").write_text("Synthetic date: 2032-01-05", encoding="utf-8")
        findings = scan_repository(root)
        self.assertFalse(any(finding.rule == "phone_number" for finding in findings))

    def test_iso_timestamp_is_not_a_phone_number(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "safe.txt").write_text("Synthetic timestamp: 2032-01-05T00:00:00Z", encoding="utf-8")
            findings = scan_repository(root)
            self.assertFalse(any(finding.rule == "phone_number" for finding in findings))

    def test_phone_number_is_blocking(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            phone = "+1 " + "555" + " 010 " + "1234"
            (root / "unsafe.txt").write_text(phone, encoding="utf-8")
            findings = scan_repository(root)
            self.assertTrue(any(finding.rule == "phone_number" for finding in findings))

    def test_hidden_excel_sheet_is_blocking(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            workbook_xml = """<?xml version="1.0" encoding="UTF-8"?>
            <workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
              <sheets><sheet name="Visible" sheetId="1"/><sheet name="Hidden" sheetId="2" state="hidden"/></sheets>
            </workbook>"""
            path = root / "unsafe.xlsx"
            with ZipFile(path, "w", ZIP_DEFLATED) as archive:
                archive.writestr("xl/workbook.xml", workbook_xml)
            findings = scan_repository(root)
            self.assertTrue(any(finding.rule == "hidden_excel_worksheet" for finding in findings))

    def test_local_dependency_directories_are_excluded(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            dependency_dir = root / "node_modules"
            dependency_dir.mkdir()
            (dependency_dir / "third_party.txt").write_text("Dependency cache", encoding="utf-8")
            self.assertEqual(scan_repository(root), [])

    def test_public_package_metadata_in_lockfile_is_not_personal_data(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            maintainer = "package" + "@" + "example.test"
            (root / "package-lock.json").write_text(f'{{"maintainer":"{maintainer}"}}', encoding="utf-8")
            self.assertEqual(scan_repository(root), [])


if __name__ == "__main__":
    unittest.main()
