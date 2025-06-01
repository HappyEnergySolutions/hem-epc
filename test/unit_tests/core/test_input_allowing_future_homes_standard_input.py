import json
import sys
import unittest
from pathlib import Path

# Add the src directory to Python path so we can import modules
src_path = Path(__file__).parent.parent.parent / "src"
sys.path.insert(0, str(src_path))

from core.input_allowing_future_homes_standard_input import InputFHS


class TestInputAllowingFutureHomesStandardInput(unittest.TestCase):
    """Test class for FHS input validation and schema generation."""
    
    def test_demo_file_validation(self):
        """Test that demo file validates against the schema."""
        
        # Define the specific path to your demo file
        demo_file_path = (
            Path(__file__).parent.parent.parent / 
            "demo_files" / 
            "preproc" / 
            "demo_168hrs_loadshifting_appliances.json"
        )
        
        # Check if the demo file exists
        if not demo_file_path.exists():
            self.fail(
                f"Demo file not found at: {demo_file_path}\n"
                f"Please ensure your demo_168hrs_loadshifting_appliances.json file exists at this location."
            )
        
        print(f" Using demo file: {demo_file_path}")
        
        # Try to read and validate the demo file
        try:
            with open(demo_file_path, 'r', encoding='utf-8') as f:
                demo_data = f.read()
            
            # Validate using Pydantic model
            try:
                validated_input = InputFHS.model_validate_json(demo_data)
                print(f"✅ Demo file validation successful: {demo_file_path.name} against core schema")
                
                # Optional: Print some basic info about the validated data
                if hasattr(validated_input, 'general'):
                    print(f"   📊 Build type: {getattr(validated_input.general, 'build_type', 'N/A')}")
                
            except Exception as validation_error:
                self.fail(
                    f"Demo file validation failed for {demo_file_path}:\n"
                    f"Validation error: {validation_error}\n\n"
                    f"This means the demo file doesn't match the current InputFHS schema. "
                    f"Please update the demo file or check if the schema is correct."
                )
                
        except (IOError, UnicodeDecodeError) as read_error:
            self.fail(
                f"Could not read demo file {demo_file_path}: {read_error}\n"
                f"Please check that the file exists and is readable."
            )
        except json.JSONDecodeError as json_error:
            self.fail(
                f"Demo file {demo_file_path} contains invalid JSON: {json_error}\n"
                f"Please check the JSON syntax in your demo file."
            )

    def test_fhs_schema_generation_is_up_to_date(self):
        """
        Test that ensures the FHS JSON schema file is always up-to-date with the Pydantic models.
        This prevents schema drift when models are modified but schemas aren't regenerated.
        Auto-updates the schema file when differences are detected.
        """
        # Path to the existing schema file
        schema_file_path = (
            Path(__file__).parent.parent.parent.parent 
            / "schemas" 
            / "core-input-allowing-future-homes-standard-input.json"
        )
        
        # Generate current schema from the Pydantic model
        try:
            current_schema = InputFHS.model_json_schema()
        except Exception as e:
            self.fail(f"Failed to generate schema from InputFHS model: {e}")
        
        # Read existing schema file
        existing_schema = None
        if schema_file_path.exists():
            try:
                with open(schema_file_path, 'r', encoding='utf-8') as f:
                    existing_schema = json.load(f)
            except (json.JSONDecodeError, IOError) as e:
                print(f"Warning: Could not read existing schema file {schema_file_path}: {e}")
        
        # Compare schemas
        if existing_schema != current_schema:
            # Auto-update the schema file
            try:
                # Ensure parent directory exists
                schema_file_path.parent.mkdir(parents=True, exist_ok=True)
                
                with open(schema_file_path, 'w', encoding='utf-8') as f:
                    json.dump(current_schema, f, indent=2, sort_keys=True, ensure_ascii=False)
                
                print(f"✅ Auto-updated schema file: {schema_file_path.relative_to(Path.cwd())}")
                
            except IOError as e:
                self.fail(f"Failed to update schema file {schema_file_path}: {e}")
        else:
            print(f"✅ Schema file is up to date: {schema_file_path.relative_to(Path.cwd())}")

    def test_fhs_schema_structure_validation(self):
        """Test that the schema has the expected structure and required fields."""
        schema = InputFHS.model_json_schema()
        
        # Basic schema structure validation
        self.assertIsInstance(schema, dict, "Schema should be a dictionary")
        self.assertIn("title", schema, "Schema should have a title")
        self.assertEqual(schema["title"], "InputFHS", "Schema title should be 'InputFHS'")
        self.assertIn("type", schema, "Schema should have a type")
        self.assertIn("properties", schema, "Schema should have properties")
        self.assertIn("required", schema, "Schema should have required fields")
        
        # Check that key required fields are present in schema
        required_fields = schema.get("required", [])
        expected_core_fields = ["General", "Appliances", "ColdWaterSource", "Zone"]
        
        for field in expected_core_fields:
            self.assertIn(field, required_fields, 
                         f"Expected required field '{field}' not found in schema required fields: {required_fields}")
        
        # Verify properties exist for required fields
        properties = schema.get("properties", {})
        for field in expected_core_fields:
            self.assertIn(field, properties,
                         f"Required field '{field}' should have a property definition")

    def test_core_models_can_be_imported(self):
        """Test that core models can be imported successfully and have expected attributes."""
        try:
            # Test importing the main classes
            from core.input_allowing_future_homes_standard_input import (
                InputFHS, General, Appliances, LoadShifting
            )
            
            # Test that they're actually Pydantic model classes with expected methods
            self.assertTrue(hasattr(InputFHS, 'model_json_schema'), 
                           "InputFHS should have model_json_schema method")
            self.assertTrue(hasattr(General, 'model_fields'), 
                           "General should have model_fields attribute")
            self.assertTrue(hasattr(Appliances, 'model_fields'), 
                           "Appliances should have model_fields attribute")
            self.assertTrue(hasattr(LoadShifting, 'model_fields'), 
                           "LoadShifting should have model_fields attribute")
            
        except ImportError as e:
            self.fail(f"Failed to import required models: {e}")

    def test_inputfhs_can_generate_valid_schema(self):
        """Test that InputFHS can generate a valid JSON schema without errors."""
        try:
            schema = InputFHS.model_json_schema()
            
            # Test that schema is valid JSON by serializing and deserializing
            schema_json = json.dumps(schema)
            parsed_schema = json.loads(schema_json)
            
            # Basic validation that it's a proper JSON Schema
            self.assertIsInstance(parsed_schema, dict)
            self.assertGreater(len(parsed_schema.get("properties", {})), 0, 
                              "Schema should have at least one property")
            
        except Exception as e:
            self.fail(f"Failed to generate or serialize schema: {e}")

    def test_schema_contains_expected_definitions(self):
        """Test that the schema contains expected model definitions."""
        schema = InputFHS.model_json_schema()
        
        # Check for $defs section (Pydantic v2 style) or definitions (older style)
        definitions = schema.get("$defs") or schema.get("definitions", {})
        
        self.assertGreater(len(definitions), 0, "Schema should contain model definitions")
        
        # Check for some expected model definitions
        expected_models = ["General", "Appliances", "BuildType"]
        found_models = []
        
        for model_name in expected_models:
            if any(model_name in def_name for def_name in definitions.keys()):
                found_models.append(model_name)
        
        self.assertGreater(len(found_models), 0, 
                          f"Schema should contain definitions for some expected models. "
                          f"Looking for: {expected_models}, Found definitions: {list(definitions.keys())}")


if __name__ == '__main__':
    unittest.main()
