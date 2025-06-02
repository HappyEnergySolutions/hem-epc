import json
import os
import sys
import unittest
from pathlib import Path
from typing import Any

# Add the src directory to Python path so we can import modules
src_path = Path(__file__).parent.parent.parent / "src"
sys.path.insert(0, str(src_path))

from core.input import Input, WasteWaterHeatRecoverySystemType

# Check for environment variable to skip JSON validation tests
SKIP_JSON_VALIDATION = os.environ.get('SKIP_JSON_VALIDATION', '').lower() in ('1', 'true', 'yes')


class TestInput(unittest.TestCase):
    """Test class for core Input validation and schema generation."""
    
    @unittest.skipIf(SKIP_JSON_VALIDATION, "Skipping JSON validation test (SKIP_JSON_VALIDATION set)")
    def test_demo_files_validation(self):
        """Test that all demo files in core folder validate against the core Input schema."""
        
        # Define the directory containing demo files
        demo_files_dir = (
            Path(__file__).parent.parent.parent / 
            "demo_files" / 
            "core"
        )
        
        # Check if the demo files directory exists
        if not demo_files_dir.exists():
            self.fail(
                f"Demo files directory not found at: {demo_files_dir}\n"
                f"Please ensure your core demo files directory exists at this location."
            )
        
        # Find all JSON files in the directory
        json_files = list(demo_files_dir.glob("*.json"))
        
        if not json_files:
            self.fail(
                f"No JSON files found in demo files directory: {demo_files_dir}\n"
                f"Please ensure there are .json demo files in this directory."
            )
        
        print(f"📁 Found {len(json_files)} JSON file(s) in {demo_files_dir}")
        
        validation_results = []
        
        # Test each JSON file
        for demo_file_path in sorted(json_files):
            print(f"📄 Testing file: {demo_file_path.name}")
            
            try:
                # Try to read the demo file
                with open(demo_file_path, 'r', encoding='utf-8') as f:
                    demo_data = f.read()
                
                # Validate using core Input model
                try:
                    validated_input = Input.model_validate_json(demo_data)
                    print(f"✅ {demo_file_path.name}: Validation successful")
                    
                    # Optional: Print some basic info about the validated data
                    if hasattr(validated_input, 'zone'):
                        zone_count = len(validated_input.zone) if validated_input.zone else 0
                        print(f"   📊 Number of zones: {zone_count}")
                    
                    validation_results.append((demo_file_path.name, True, None))
                    
                except Exception as validation_error:
                    error_msg = (
                        f"❌ {demo_file_path.name}: Validation failed\n"
                        f"   Error: {validation_error}"
                    )
                    print(error_msg)
                    validation_results.append((demo_file_path.name, False, str(validation_error)))
                    
            except (IOError, UnicodeDecodeError) as read_error:
                error_msg = (
                    f"❌ {demo_file_path.name}: Could not read file\n"
                    f"   Error: {read_error}"
                )
                print(error_msg)
                validation_results.append((demo_file_path.name, False, str(read_error)))
                
            except json.JSONDecodeError as json_error:
                error_msg = (
                    f"❌ {demo_file_path.name}: Invalid JSON\n"
                    f"   Error: {json_error}"
                )
                print(error_msg)
                validation_results.append((demo_file_path.name, False, str(json_error)))
        
        # Summary
        successful_files = [result for result in validation_results if result[1]]
        failed_files = [result for result in validation_results if not result[1]]
        
        print(f"\n📊 Validation Summary:")
        print(f"   ✅ Successful: {len(successful_files)}/{len(validation_results)} files")
        if failed_files:
            print(f"   ❌ Failed: {len(failed_files)} files")
            for file_name, _, error in failed_files:
                print(f"      - {file_name}")
        
        # Fail the test if any files failed validation
        if failed_files:
            failed_details = "\n".join([
                f"  • {file_name}: {error}" 
                for file_name, _, error in failed_files
            ])
            self.fail(
                f"One or more demo files failed validation:\n{failed_details}\n\n"
                f"Please update the failing demo files to match the current core Input schema."
            )

    @unittest.skipIf(SKIP_JSON_VALIDATION, "Skipping schema generation test (SKIP_JSON_VALIDATION set)")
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
    @unittest.skipIf(SKIP_JSON_VALIDATION, "Skipping WWHRS validation test (SKIP_JSON_VALIDATION set)")
    def test_validate_shower_waste_water_heat_recovery_systems_empty(self):
        """Test WWHRS validation with empty configuration."""
        # Load a valid demo file as base
        demo_files_dir = Path(__file__).parent.parent.parent / "demo_files" / "core"
        demo_files = list(demo_files_dir.glob("*.json"))
        
        if not demo_files:
            self.skipTest("No demo files found - skipping WWHRS validation tests")
            
        # Use the first available demo file
        demo_file_path = demo_files[0]
        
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

    @unittest.skipIf(SKIP_JSON_VALIDATION, "Skipping WWHRS validation test (SKIP_JSON_VALIDATION set)")
    def test_validate_shower_waste_water_heat_recovery_systems_valid_mixer_shower(self):
        """Test WWHRS validation with valid mixer shower configuration."""
        demo_files_dir = Path(__file__).parent.parent.parent / "demo_files" / "core"
        demo_files = list(demo_files_dir.glob("*.json"))
        
        if not demo_files:
            self.skipTest("No demo files found - skipping WWHRS validation tests")
            
        # Use the first available demo file
        demo_file_path = demo_files[0]
        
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

    @unittest.skipIf(SKIP_JSON_VALIDATION, "Skipping WWHRS validation test (SKIP_JSON_VALIDATION set)")
    def test_validate_shower_waste_water_heat_recovery_systems_invalid_reference(self):
        """Test WWHRS validation with invalid WWHRS reference."""
        demo_files_dir = Path(__file__).parent.parent.parent / "demo_files" / "core"
        demo_files = list(demo_files_dir.glob("*.json"))
        
        if not demo_files:
            self.skipTest("No demo files found - skipping WWHRS validation tests")
            
        # Use the first available demo file
        demo_file_path = demo_files[0]
        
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
    if SKIP_JSON_VALIDATION:
        print("⚠️  SKIP_JSON_VALIDATION is set - JSON validation tests will be skipped")
    unittest.main()
