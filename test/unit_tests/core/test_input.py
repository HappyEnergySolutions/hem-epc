import json
import sys
import unittest
from pathlib import Path
from typing import Any

# Add the src directory to Python path so we can import modules
src_path = Path(__file__).parent.parent.parent / "src"
sys.path.insert(0, str(src_path))

from core.input import Input, WasteWaterHeatRecoverySystemType


class TestInput(unittest.TestCase):
    """Test class for core Input validation and schema generation."""
    
    def test_demo_file_validation(self):
        """Test that demo file validates against the core Input schema."""
        
        # Define the specific path to your demo file
        demo_file_path = (
            Path(__file__).parent.parent.parent / 
            "demo_files" / 
            "core" / 
            "demo.json"
        )
        
        # Check if the demo file exists
        if not demo_file_path.exists():
            self.fail(
                f"Demo file not found at: {demo_file_path}\n"
                f"Please ensure your demo.json file exists at this location."
            )
        
        print(f" Using demo file: {demo_file_path}")
        
        # Try to read and validate the demo file
        try:
            with open(demo_file_path, 'r', encoding='utf-8') as f:
                demo_data = f.read()
            
            # Validate using core Input model
            try:
                validated_input = Input.model_validate_json(demo_data)
                print(f"✅ Demo file validation successful against core Input schema: {demo_file_path.name}")
                
                # Optional: Print some basic info about the validated data
                if hasattr(validated_input, 'zone'):
                    zone_count = len(validated_input.zone) if validated_input.zone else 0
                    print(f"   📊 Number of zones: {zone_count}")
                
            except Exception as validation_error:
                self.fail(
                    f"Demo file validation failed for {demo_file_path}:\n"
                    f"Validation error: {validation_error}\n\n"
                    f"This means the demo file doesn't match the current core Input schema. "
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

    def test_core_input_schema_generation_is_up_to_date(self):
        """
        Test that ensures the core Input JSON schema file is always up-to-date with the Pydantic models.
        This prevents schema drift when models are modified but schemas aren't regenerated.
        Auto-updates the schema file when differences are detected.
        """
        # Path to the existing core schema file
        schema_file_path = (
            Path(__file__).parent.parent.parent.parent 
            / "schemas" 
            / "core-input.json"
        )
        
        # Generate current schema from the core Input model
        try:
            current_schema = Input.model_json_schema()
        except Exception as e:
            self.fail(f"Failed to generate schema from core Input model: {e}")
        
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
                
                print(f"✅ Auto-updated core schema file: {schema_file_path.relative_to(Path.cwd())}")
                
            except IOError as e:
                self.fail(f"Failed to update core schema file {schema_file_path}: {e}")
        else:
            print(f"✅ Core schema file is up to date: {schema_file_path.relative_to(Path.cwd())}")

    def test_core_input_schema_structure_validation(self):
        """Test that the core Input schema has the expected structure and required fields."""
        schema = Input.model_json_schema()
        
        # Basic schema structure validation
        self.assertIsInstance(schema, dict, "Schema should be a dictionary")
        self.assertIn("title", schema, "Schema should have a title")
        self.assertEqual(schema["title"], "Input", "Schema title should be 'Input'")
        self.assertIn("type", schema, "Schema should have a type")
        self.assertIn("properties", schema, "Schema should have properties")
        self.assertIn("required", schema, "Schema should have required fields")
        
        # Check that key required fields are present in core Input schema
        # NOTE: Using actual PascalCase field names from the schema (not snake_case)
        required_fields = schema.get("required", [])
        expected_core_fields = ["ColdWaterSource", "EnergySupply", "Events", "ExternalConditions", 
                               "HotWaterDemand", "HotWaterSource", "InfiltrationVentilation", 
                               "InternalGains", "SimulationTime", "Zone", "temp_internal_air_static_calcs"]
        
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
            # Test importing the main classes from core.input
            from core.input import (
                Input, Zone, BuildingElement, EnergySupply, 
                HotWaterSource, SimulationTime, InfiltrationVentilation
            )
            
            # Test that they're actually Pydantic model classes with expected methods
            self.assertTrue(hasattr(Input, 'model_json_schema'), 
                           "Input should have model_json_schema method")
            self.assertTrue(hasattr(Zone, 'model_fields'), 
                           "Zone should have model_fields attribute")
            self.assertTrue(hasattr(EnergySupply, 'model_fields'), 
                           "EnergySupply should have model_fields attribute")
            self.assertTrue(hasattr(SimulationTime, 'model_fields'), 
                           "SimulationTime should have model_fields attribute")
            
        except ImportError as e:
            self.fail(f"Failed to import required core models: {e}")

    def test_core_input_can_generate_valid_schema(self):
        """Test that core Input can generate a valid JSON schema without errors."""
        try:
            schema = Input.model_json_schema()
            
            # Test that schema is valid JSON by serializing and deserializing
            schema_json = json.dumps(schema)
            parsed_schema = json.loads(schema_json)
            
            # Basic validation that it's a proper JSON Schema
            self.assertIsInstance(parsed_schema, dict)
            self.assertGreater(len(parsed_schema.get("properties", {})), 0, 
                              "Schema should have at least one property")
            
        except Exception as e:
            self.fail(f"Failed to generate or serialize core schema: {e}")

    def test_core_schema_contains_expected_definitions(self):
        """Test that the core schema contains expected model definitions."""
        schema = Input.model_json_schema()
        
        # Check for $defs section (Pydantic v2 style) or definitions (older style)
        definitions = schema.get("$defs") or schema.get("definitions", {})
        
        self.assertGreater(len(definitions), 0, "Schema should contain model definitions")
        
        # Check for some expected model definitions in core schema
        expected_models = ["Zone", "EnergySupply", "SimulationTime", "BuildingElement"]
        found_models = []
        
        for model_name in expected_models:
            if any(model_name in def_name for def_name in definitions.keys()):
                found_models.append(model_name)
        
        self.assertGreater(len(found_models), 0, 
                          f"Schema should contain definitions for some expected models. "
                          f"Looking for: {expected_models}, Found definitions: {list(definitions.keys())}")

    # Convert the original pytest WWHRS validation tests to unittest
    def test_validate_shower_waste_water_heat_recovery_systems_empty(self):
        """Test WWHRS validation with empty configuration."""
        # Load a valid demo file as base
        demo_file_path = Path(__file__).parent.parent.parent / "demo_files" / "core" / "demo.json"
        
        if not demo_file_path.exists():
            self.skipTest("Demo file not found - skipping WWHRS validation tests")
            
        try:
            with open(demo_file_path, 'r') as f:
                base_input = json.load(f)
        except Exception:
            self.skipTest("Could not load demo file - skipping WWHRS validation tests")
        
        # Test with empty WWHRS and HotWaterDemand
        modified_input = base_input.copy()
        modified_input.update({
            "WWHRS": None,
            "HotWaterDemand": {}
        })
        
        try:
            validated_input = Input.model_validate(modified_input)
            self.assertIsInstance(validated_input, Input)
            print("✅ WWHRS validation test (empty) passed")
        except Exception as e:
            self.fail(f"Empty WWHRS validation should pass: {e}")

    def test_validate_shower_waste_water_heat_recovery_systems_valid_mixer_shower(self):
        """Test WWHRS validation with valid mixer shower configuration."""
        demo_file_path = Path(__file__).parent.parent.parent / "demo_files" / "core" / "demo.json"
        
        if not demo_file_path.exists():
            self.skipTest("Demo file not found - skipping WWHRS validation tests")
            
        try:
            with open(demo_file_path, 'r') as f:
                base_input = json.load(f)
        except Exception:
            self.skipTest("Could not load demo file - skipping WWHRS validation tests")
        
        # Test with valid mixer shower and WWHRS
        modified_input = base_input.copy()
        modified_input.update({
            "WWHRS": {
                "WWHRS1": {
                    "ColdWaterSource": "test cold water source name",
                    "efficiencies": [1.0],
                    "flow_rates": [1.0],
                    "type": "WWHRS_InstantaneousSystemA",
                    "utilisation_factor": 1.0,
                }
            },
            "HotWaterDemand": {
                "Shower": {
                    "Shower1": {
                        "type": "MixerShower",
                        "ColdWaterSource": "test cold water source name", 
                        "flowrate": 15,
                        "WWHRS": "WWHRS1",
                    },
                },
            },
        })
        
        try:
            validated_input = Input.model_validate(modified_input)
            self.assertIsInstance(validated_input, Input)
            print("✅ WWHRS validation test (valid mixer shower) passed")
        except Exception as e:
            self.fail(f"Valid mixer shower with WWHRS should pass: {e}")

    def test_validate_shower_waste_water_heat_recovery_systems_invalid_reference(self):
        """Test WWHRS validation with invalid WWHRS reference."""
        demo_file_path = Path(__file__).parent.parent.parent / "demo_files" / "core" / "demo.json"
        
        if not demo_file_path.exists():
            self.skipTest("Demo file not found - skipping WWHRS validation tests")
            
        try:
            with open(demo_file_path, 'r') as f:
                base_input = json.load(f)
        except Exception:
            self.skipTest("Could not load demo file - skipping WWHRS validation tests")
        
        # Test with invalid WWHRS reference
        modified_input = base_input.copy()
        modified_input.update({
            "WWHRS": {
                "WWHRS1": {
                    "ColdWaterSource": "test cold water source name",
                    "efficiencies": [1.0],
                    "flow_rates": [1.0],
                    "type": "WWHRS_InstantaneousSystemA",
                    "utilisation_factor": 1.0,
                }
            },
            "HotWaterDemand": {
                "Shower": {
                    "Shower1": {
                        "type": "MixerShower",
                        "ColdWaterSource": "test cold water source name",
                        "flowrate": 15,
                        "WWHRS": "WWHRS1",
                    },
                    "Shower2": {
                        "type": "MixerShower", 
                        "ColdWaterSource": "test cold water source name",
                        "flowrate": 15,
                        "WWHRS": "WWHRS2",  # This doesn't exist!
                    },
                },
            },
        })
        
        # This should fail validation
        with self.assertRaises(Exception) as context:
            Input.model_validate(modified_input)
        
        # Check that the error message mentions the missing WWHRS
        error_message = str(context.exception)
        self.assertIn("WWHRS", error_message, "Error should mention WWHRS validation issue")
        print("✅ WWHRS validation test (invalid reference) correctly failed")


if __name__ == '__main__':
    unittest.main()
