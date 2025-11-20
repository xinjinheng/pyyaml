import sys
import os
# Add lib directory to path
lib_path = os.path.abspath('lib')
sys.path.insert(0, lib_path)
print(f"Added lib path: {lib_path}")
print(f"Python path: {sys.path}")

# Import yaml
import yaml

print("\nTesting SchemaValidator...")
# Test simple schema
schema = {
    "type": "object",
    "properties": {
        "name": {"type": "string"},
        "age": {"type": "integer"}
    },
    "required": ["name"]
}

# Test YAML data
yaml_data = """
name: John Doe
age: "30"
"""

print(f"Schema: {schema}")
print(f"YAML data: {yaml_data}")

try:
    loader = yaml.SchemaLoader(yaml_data, schema)
    result = loader.get_single_data()
    print(f"Result: {result}")
    print(f"Repair log: {loader.get_repair_log()}")
    print("✓ Test passed")
except Exception as e:
    print(f"✗ Test failed: {e}")
    import traceback
    traceback.print_exc()
