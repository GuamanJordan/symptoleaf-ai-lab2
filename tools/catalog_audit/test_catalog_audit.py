import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


CATALOG_TOOL = Path(__file__).resolve().parent
FIXTURES = CATALOG_TOOL / "fixtures"


class CatalogAuditTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.classes = Path(directory.name) / "clases.json"
        self.translations = Path(directory.name) / "clases_es.json"
        for path in (self.classes, self.translations):
            path.write_bytes((FIXTURES / path.name).read_bytes())

    def rewrite(self, path, transform):
        data = json.loads(path.read_text(encoding="utf-8"))
        transform(data)
        path.write_text(json.dumps(data), encoding="utf-8")

    def run_audit(self, status, *args):
        result = subprocess.run(
            [sys.executable, str(CATALOG_TOOL), *map(str, args)],
            capture_output=True, text=True, encoding="utf-8", check=False,
        )
        self.assertEqual(result.returncode, status, result.stdout + result.stderr)
        self.assertEqual(result.stderr, "")
        report = json.loads(result.stdout)
        self.assertEqual(set(report), {"valid", "classes_count", "errors", "warnings"})
        self.assertIs(report["valid"], status == 0)
        self.assertIsInstance(report["classes_count"], int)
        self.assertIsInstance(report["warnings"], list)
        return report

    def audit_files(self, status):
        return self.run_audit(status, "--classes", self.classes, "--translations", self.translations)

    def assert_error(self, code, name=None, status=1):
        errors = self.audit_files(status)["errors"]
        self.assertTrue(any(error["code"] == code and error.get("class_name") == name
                            and error["message"] for error in errors), errors)

    def test_valid_catalog_and_unchanged_inputs(self):
        expected_bytes = [path.read_bytes() for path in (self.classes, self.translations)]
        report = self.audit_files(0)
        self.assertEqual(report, {"valid": True, "classes_count": 2, "errors": [], "warnings": []})
        self.assertEqual([path.read_bytes() for path in (self.classes, self.translations)], expected_bytes)

    def test_different_keys(self):
        name = "Tomato___healthy"
        self.rewrite(self.translations, lambda data: data.update(other=data.pop(name)))
        errors = self.audit_files(1)["errors"]
        self.assertEqual([(error["code"], error["class_name"]) for error in errors], [
            ("missing_translation", name), ("unexpected_translation", "other"),
        ])

    def test_repeated_index(self):
        name = "Tomato___Early_blight"
        self.rewrite(self.classes, lambda data: data.update({name: 0}))
        self.assert_error("duplicate_index", name)

    def test_index_gap(self):
        self.rewrite(self.classes, lambda data: data.update(Tomato___Early_blight=2))
        self.assert_error("nonconsecutive_indices")

    def test_boolean_index(self):
        self.rewrite(self.classes, lambda data: data.update(Tomato___Early_blight=True))
        self.assert_error("invalid_index", "Tomato___Early_blight")

    def test_blank_translation(self):
        self.rewrite(self.translations, lambda data: data["Tomato___healthy"].update(disease=" "))
        self.assert_error("invalid_translation_field", "Tomato___healthy")

    def test_nonboolean_health(self):
        self.rewrite(self.translations, lambda data: data["Tomato___healthy"].update(is_healthy=1))
        self.assert_error("invalid_translation_field", "Tomato___healthy")

    def test_invalid_json(self):
        for contents in ('{"Tomato___healthy":', '{"Tomato___healthy": NaN}'):
            with self.subTest(contents=contents):
                self.classes.write_text(contents, encoding="utf-8")
                self.assert_error("invalid_json")

    def test_duplicate_key_at_top_level(self):
        self.classes.write_text('{"Tomato___healthy": 0, "Tomato___healthy": 1}', encoding="utf-8")
        self.assert_error("duplicate_key")

    def test_duplicate_key_in_nested_object(self):
        self.translations.write_text('{"Tomato___healthy": {"plant": "A", "plant": "B"}}', encoding="utf-8")
        self.assert_error("duplicate_key")

    def test_missing_file(self):
        self.translations.unlink()
        self.assert_error("read_error", status=2)

    def test_missing_arguments(self):
        report = self.run_audit(2, "--classes", self.classes)
        self.assertEqual(report["errors"][0]["code"], "invalid_arguments")

    def test_nonempty_object_required(self):
        for contents in ("{}", "[]", "null"):
            with self.subTest(contents=contents):
                self.classes.write_text(contents, encoding="utf-8")
                self.assert_error("invalid_catalog")

    def test_blank_class_name(self):
        self.rewrite(self.classes, lambda data: data.update({" ": data.pop("Tomato___healthy")}))
        self.assert_error("invalid_class_name", " ")
