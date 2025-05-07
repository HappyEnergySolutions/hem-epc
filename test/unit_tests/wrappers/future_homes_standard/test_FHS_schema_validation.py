import json
import os
import unittest

from wrappers.future_homes_standard.FHS_schema_validation import apply_schema_validation


class TestApplySchemaValidation(unittest.TestCase):
    def setUp(self):
        input_path = os.path.join(os.path.dirname(__file__), "fixtures", "minimal_FHS_input.json")
        with open(input_path, 'r') as input_file:
            self.project_dict = json.load(input_file)

    def test_valid_input_does_not_raise(self):
        apply_schema_validation(self.project_dict)

    def test_invalid_input_raises(self):
        self.project_dict["NumberOfBedrooms"] = "2"
        with self.assertRaises(ValueError):
            apply_schema_validation(self.project_dict)
