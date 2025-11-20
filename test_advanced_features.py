import os
import sys

# Add lib directory to path
sys.path.insert(0, os.path.abspath('lib'))

import yaml

def test_additional_properties():
    """测试additionalProperties约束"""
    print("Testing additionalProperties constraint...")
    
    # 测试1: additionalProperties: false 移除额外属性
    schema = {
        "type": "object",
        "properties": {
            "name": {"type": "string"},
            "age": {"type": "integer"}
        },
        "required": ["name"],
        "additionalProperties": False
    }
    
    yaml_data = """
name: John
age: "25"
extra: value
invalid: data
"""
    
    loader = yaml.SchemaLoader(yaml_data, schema)
    data = loader.get_single_data()
    repair_log = loader.get_repair_log()
    
    print(f"  Result: {data}")
    print(f"  Repair log entries: {len(repair_log)}")
    for entry in repair_log:
        print(f"    - {entry['problem']} -> {entry['solution']}")
    
    # 验证额外属性已被移除
    assert 'extra' not in data
    assert 'invalid' not in data
    print("  ✓ additionalProperties: false works correctly")
    
    # 测试2: additionalProperties: schema 验证额外属性
    schema = {
        "type": "object",
        "properties": {
            "name": {"type": "string"}
        },
        "additionalProperties": {"type": "integer"}
    }
    
    yaml_data = """
name: John
age: "25"
score: "95"
extra: "30"
"""
    
    loader = yaml.SchemaLoader(yaml_data, schema)
    data = loader.get_single_data()
    repair_log = loader.get_repair_log()
    
    print(f"  Result: {data}")
    print(f"  Repair log entries: {len(repair_log)}")
    for entry in repair_log:
        print(f"    - {entry['problem']} -> {entry['solution']}")
    
    assert isinstance(data['age'], int)
    assert isinstance(data['score'], int)
    assert isinstance(data['extra'], int)
    print("  ✓ additionalProperties with schema works correctly")
    print()

def test_unique_items():
    """测试uniqueItems约束"""
    print("Testing uniqueItems constraint...")
    
    schema = {
        "type": "array",
        "items": {"type": "string"},
        "uniqueItems": True
    }
    
    yaml_data = """
- apple
- banana
- apple
- cherry
- banana
"""
    
    loader = yaml.SchemaLoader(yaml_data, schema)
    data = loader.get_single_data()
    repair_log = loader.get_repair_log()
    
    print(f"  Original: ['apple', 'banana', 'apple', 'cherry', 'banana']")
    print(f"  Result: {data}")
    print(f"  Repair log entries: {len(repair_log)}")
    for entry in repair_log:
        print(f"    - {entry['problem']} -> {entry['solution']}")
    
    assert len(data) == 3
    assert set(data) == {'apple', 'banana', 'cherry'}
    print("  ✓ uniqueItems works correctly")
    print()

def test_nested_defaults():
    """测试嵌套结构的默认值"""
    print("Testing nested defaults...")
    
    schema = {
        "type": "object",
        "properties": {
            "name": {"type": "string", "default": "Unknown"},
            "address": {
                "type": "object",
                "properties": {
                    "city": {"type": "string", "default": "Beijing"},
                    "zip": {"type": "integer", "default": 100000}
                },
                "required": ["city", "zip"]
            },
            "tags": {
                "type": "array",
                "items": {"type": "string"},
                "minItems": 2,
                "default": ["tag1", "tag2"]
            }
        },
        "required": ["name", "address"]
    }
    
    yaml_data = """
name: John
"""
    
    loader = yaml.SchemaLoader(yaml_data, schema)
    data = loader.get_single_data()
    repair_log = loader.get_repair_log()
    
    print(f"  Result: {data}")
    print(f"  Repair log entries: {len(repair_log)}")
    for entry in repair_log:
        print(f"    - {entry['problem']} -> {entry['solution']}")
    
    assert 'address' in data
    assert data['address']['city'] == 'Beijing'
    assert data['address']['zip'] == 100000
    assert 'tags' in data
    assert len(data['tags']) >= 2
    print("  ✓ Nested defaults work correctly")
    print()

def test_advanced_number_constraints():
    """测试高级数字约束"""
    print("Testing advanced number constraints...")
    
    schema = {
        "type": "object",
        "properties": {
            "age": {"type": "integer", "minimum": 18, "maximum": 99},
            "score": {"type": "number", "minimum": 0.0, "maximum": 100.0}
        },
        "required": ["age", "score"]
    }
    
    yaml_data = """
age: "15"
score: "120.5"
"""
    
    loader = yaml.SchemaLoader(yaml_data, schema)
    data = loader.get_single_data()
    repair_log = loader.get_repair_log()
    
    print(f"  Original: age='15', score='120.5'")
    print(f"  Result: age={data['age']}, score={data['score']}")
    print(f"  Repair log entries: {len(repair_log)}")
    for entry in repair_log:
        print(f"    - {entry['problem']} -> {entry['solution']}")
    
    assert data['age'] == 18  # 最小值限制
    assert data['score'] == 100.0  # 最大值限制
    print("  ✓ Number constraints (minimum/maximum) work correctly")
    print()

def test_string_pattern():
    """测试字符串正则表达式模式"""
    print("Testing string pattern...")
    
    schema = {
        "type": "object",
        "properties": {
            "email": {"type": "string", "pattern": "^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\\.[a-zA-Z]{2,}$"},
            "phone": {"type": "string", "pattern": "^\\d{11}$"}
        },
        "required": ["email", "phone"]
    }
    
    yaml_data = """
email: john@example.com
phone: "13812345678"
"""
    
    loader = yaml.SchemaLoader(yaml_data, schema)
    data = loader.get_single_data()
    repair_log = loader.get_repair_log()
    
    print(f"  Result: {data}")
    print(f"  Repair log entries: {len(repair_log)}")
    for entry in repair_log:
        print(f"    - {entry['problem']} -> {entry['solution']}")
    
    print("  ✓ Pattern matching works for valid inputs")
    print()

def main():
    """运行所有高级特性测试"""
    print("=== Testing Advanced JSON Schema Features ===\n")
    
    test_functions = [
        test_additional_properties,
        test_unique_items,
        test_nested_defaults,
        test_advanced_number_constraints,
        test_string_pattern
    ]
    
    passed = 0
    failed = 0
    
    for test_func in test_functions:
        try:
            test_func()
            passed += 1
        except Exception as e:
            print(f"✗ {test_func.__name__} failed with error: {e}")
            failed += 1
    
    print(f"\n=== Test Summary ===")
    print(f"Total tests: {len(test_functions)}")
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")
    
    if failed == 0:
        print("\n✓ All tests passed!")
    else:
        print(f"\n✗ {failed} tests failed!")
    
    return failed == 0

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
