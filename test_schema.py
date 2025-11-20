#!/usr/bin/env python3
import sys
import os

# Add lib directory to path
lib_path = os.path.abspath(os.path.join(os.path.dirname(__file__), 'lib'))
sys.path.insert(0, lib_path)

import yaml
from yaml.validator import SchemaValidator, SchemaValidationError

def test_basic_validation():
    """Test basic schema validation"""
    schema = {
        "type": "object",
        "properties": {
            "name": {"type": "string"},
            "age": {"type": "integer"},
            "active": {"type": "boolean"}
        },
        "required": ["name"]
    }
    
    yaml_data = """
name: John Doe
age: 30
active: true
"""
    
    loader = yaml.SchemaLoader(yaml_data, schema)
    data = loader.get_single_data()
    
    assert data["name"] == "John Doe"
    assert data["age"] == 30
    assert data["active"] == True
    assert loader.get_repair_log() == []
    
    print("✓ Basic validation test passed")

def test_type_conversion():
    """Test automatic type conversion"""
    schema = {
        "type": "object",
        "properties": {
            "age": {"type": "integer"},
            "price": {"type": "number"},
            "active": {"type": "boolean"},
            "count": {"type": "integer", "default": 0}
        }
    }
    
    yaml_data = """
age: "25"
price: "19.99"
active: "yes"
"""
    
    loader = yaml.SchemaLoader(yaml_data, schema)
    data = loader.get_single_data()
    
    assert data["age"] == 25
    assert data["price"] == 19.99
    assert data["active"] == True
    assert data["count"] == 0
    
    print("✓ Type conversion test passed")

def test_field_completion():
    """Test field completion with default values"""
    schema = {
        "type": "object",
        "properties": {
            "name": {"type": "string"},
            "email": {"type": "string", "default": "user@example.com"},
            "active": {"type": "boolean", "default": False}
        },
        "required": ["name"]
    }
    
    yaml_data = """
name: Jane Smith
"""
    
    loader = yaml.SchemaLoader(yaml_data, schema)
    data = loader.get_single_data()
    
    assert data["name"] == "Jane Smith"
    assert data["email"] == "user@example.com"
    assert data["active"] == False
    
    print("✓ Field completion test passed")

def test_sequence_validation():
    """Test sequence validation and repair"""
    schema = {
        "type": "object",
        "properties": {
            "items": {
                "type": "array",
                "items": {"type": "string"},
                "minItems": 3,
                "default": ["default1", "default2", "default3"]
            }
        }
    }
    
    yaml_data = """
items: ["item1"]
"""
    
    loader = yaml.SchemaLoader(yaml_data, schema)
    data = loader.get_single_data()
    
    assert len(data["items"]) >= 3
    
    print("✓ Sequence validation test passed")

def test_complex_schema():
    """Test complex schema with references"""
    schema = {
        "type": "object",
        "properties": {
            "user": {
                "$ref": "#/definitions/User"
            },
            "tags": {
                "type": "array",
                "items": {"type": "string"}
            }
        },
        "definitions": {
            "User": {
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                    "age": {"type": "integer"}
                },
                "required": ["name", "age"]
            }
        }
    }
    
    yaml_data = """
user:
  name: John Doe
  age: "30"
tags: ["admin", "user"]
"""
    
    loader = yaml.SchemaLoader(yaml_data, schema)
    data = loader.get_single_data()
    
    assert data["user"]["name"] == "John Doe"
    assert data["user"]["age"] == 30
    assert data["tags"] == ["admin", "user"]
    
    print("✓ Complex schema test passed")

if __name__ == "__main__":
    try:
        test_basic_validation()
        test_type_conversion()
        test_field_completion()
        test_sequence_validation()
        test_complex_schema()
        print("\nAll tests passed!")
    except AssertionError as e:
        print(f"\nTest failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
