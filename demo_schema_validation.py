#!/usr/bin/env python3
"""
Demo script showing PyYAML with built-in YAML schema validation and auto-repair features
"""
import sys
import os

# Add lib directory to path
lib_path = os.path.abspath(os.path.join(os.path.dirname(__file__), 'lib'))
sys.path.insert(0, lib_path)

import yaml

def main():
    print("=== PyYAML Schema Validation & Auto-Repair Demo ===\n")

    # Define a schema for validation
    schema = {
        "type": "object",
        "properties": {
            "name": {"type": "string", "description": "Name of the user"},
            "age": {"type": "integer", "description": "Age of the user"},
            "email": {"type": "string", "pattern": r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\\.[a-zA-Z]{2,}$", "description": "Email address"},
            "active": {"type": "boolean", "default": True, "description": "Whether user is active"},
            "tags": {"type": "array", "items": {"type": "string"}, "minItems": 2, "description": "List of tags"},
            "score": {"type": "number", "default": 0.0, "description": "Score"}
        },
        "required": ["name", "age"],
        "description": "User information schema"
    }

    print("1. Schema Definition:")
    print(yaml.dump(schema, default_flow_style=False))

    # YAML data to validate (contains some issues)
    yaml_data = """
name: "John Doe"
age: "30"
email: "john.doe@example.com"
active: "yes"
tags: ["admin"]
"""

    print("2. Input YAML Data:")
    print(yaml_data)

    # Use SchemaLoader to validate and repair
    print("3. Validating and Repairing...")
    try:
        loader = yaml.SchemaLoader(yaml_data, schema)
        validated_data = loader.get_single_data()
        repair_log = loader.get_repair_log()

        print("4. Validation Results:")
        if repair_log:
            print(f"   \033[93m⚠️  Auto-repaired {len(repair_log)} issues:\033[0m")
            for repair in repair_log:
                print(f"     - {repair}")
        else:
            print(f"   \033[92m✓ No issues found, data is valid\033[0m")

        print(f"\n5. Final Validated Data:")
        print(yaml.dump(validated_data, default_flow_style=False))

    except yaml.SchemaValidationError as e:
        print(f"   \033[91m✗ Validation failed: {e}\033[0m")
        print(f"   Problem: {e.problem}")
        print(f"   Solution: {e.solution}")
        print(f"   At line {e.problem_mark.line+1}, column {e.problem_mark.column+1}")
    except Exception as e:
        print(f"   \033[91m✗ Error: {e}\033[0m")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
