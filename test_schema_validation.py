import yaml

# Test 1: Type conversion test
print("=== Test 1: Type Conversion ===")
schema = {
    "type": "object",
    "properties": {
        "name": {"type": "string"},
        "age": {"type": "integer"},
        "price": {"type": "number"},
        "active": {"type": "boolean"},
        "tags": {"type": "array", "items": {"type": "string"}}
    },
    "required": ["name", "age"]
}

yaml_data = """
name: John Doe
age: "30"
price: "29.99"
active: "yes"
tags: ["tag1", "tag2"]
"""

try:
    loader = yaml.SchemaLoader(yaml_data, schema)
    data = loader.get_single_data()
    print("✓ Loaded data:", data)
    print("  Repair log:", loader.get_repair_log())
except Exception as e:
    print("✗ Error:", e)

# Test 2: Field completion with default values
print("\n=== Test 2: Field Completion ===")
schema = {
    "type": "object",
    "properties": {
        "name": {"type": "string"},
        "age": {"type": "integer"},
        "email": {"type": "string", "default": "user@example.com"},
        "active": {"type": "boolean", "default": True}
    },
    "required": ["name"]
}

yaml_data = """
name: Jane Smith
age: 25
"""

try:
    loader = yaml.SchemaLoader(yaml_data, schema)
    data = loader.get_single_data()
    print("✓ Loaded data:", data)
    print("  Repair log:", loader.get_repair_log())
except Exception as e:
    print("✗ Error:", e)

# Test 3: Sequence validation and repair
print("\n=== Test 3: Sequence Validation ===")
schema = {
    "type": "object",
    "properties": {
        "items": {
            "type": "array",
            "items": {"type": "string", "default": "default"},
            "minItems": 3,
            "maxItems": 5
        }
    }
}

yaml_data = """
items: ["item1", "item2"]
"""

try:
    loader = yaml.SchemaLoader(yaml_data, schema)
    data = loader.get_single_data()
    print("✓ Loaded data:", data)
    print("  Repair log:", loader.get_repair_log())
except Exception as e:
    print("✗ Error:", e)

# Test 4: String validation and repair
print("\n=== Test 4: String Validation ===")
schema = {
    "type": "object",
    "properties": {
        "name": {"type": "string", "maxLength": 10},
        "email": {"type": "string", "pattern": r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\\.[a-zA-Z]{2,}$"}
    }
}

yaml_data = """
name: "Johnathan Doe"
email: "user@example.com"
"""

try:
    loader = yaml.SchemaLoader(yaml_data, schema)
    data = loader.get_single_data()
    print("✓ Loaded data:", data)
    print("  Repair log:", loader.get_repair_log())
except Exception as e:
    print("✗ Error:", e)

# Test 5: Complex schema with $ref
print("\n=== Test 5: Complex Schema with $ref ===")
schema = {
    "type": "object",
    "properties": {
        "user": {
            "$ref": "#/definitions/User"
        },
        "products": {
            "type": "array",
            "items": {"$ref": "#/definitions/Product"}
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
        },
        "Product": {
            "type": "object",
            "properties": {
                "name": {"type": "string"},
                "price": {"type": "number", "default": 0.0}
            },
            "required": ["name"]
        }
    }
}

yaml_data = """
user:
  name: John Doe
  age: "30"
products:
  - name: Product 1
    price: "19.99"
  - name: Product 2
"""

try:
    loader = yaml.SchemaLoader(yaml_data, schema)
    data = loader.get_single_data()
    print("✓ Loaded data:", data)
    print("  Repair log:", loader.get_repair_log())
except Exception as e:
    print("✗ Error:", e)
