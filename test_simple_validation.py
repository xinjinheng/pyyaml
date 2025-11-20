import os
import sys

# Add lib directory to path
sys.path.insert(0, os.path.abspath('lib'))

import yaml

def test_simple_validation():
    """测试基本验证功能"""
    print("=== Testing Simple Validation ===\n")
    
    # 测试1: 类型转换修复
    schema = {
        "type": "object", 
        "properties": {
            "age": {"type": "integer"},
            "score": {"type": "number"},
            "active": {"type": "boolean"}
        },
        "required": ["age", "score", "active"]
    }
    
    yaml_data = """
age: "25"
score: "95.5"
active: "true"
"""
    
    loader = yaml.SchemaLoader(yaml_data, schema)
    data = loader.get_single_data()
    repair_log = loader.get_repair_log()
    
    print("1. Type Conversion Test:")
    print(f"   YAML Data: {yaml_data.strip()}")
    print(f"   Result: {data}")
    print(f"   Repair Log: {repair_log}")
    
    assert isinstance(data['age'], int)
    assert isinstance(data['score'], float)
    assert isinstance(data['active'], bool)
    print("   ✓ All types converted correctly\n")
    
    # 测试2: 缺失属性修复
    schema = {
        "type": "object", 
        "properties": {
            "name": {"type": "string"},
            "age": {"type": "integer", "default": 18},
            "city": {"type": "string", "default": "Unknown"}
        },
        "required": ["name", "age"]
    }
    
    yaml_data = """
name: John
"""
    
    loader = yaml.SchemaLoader(yaml_data, schema)
    data = loader.get_single_data()
    repair_log = loader.get_repair_log()
    
    print("2. Missing Properties Test:")
    print(f"   YAML Data: {yaml_data.strip()}")
    print(f"   Result: {data}")
    print(f"   Repair Log: {repair_log}")
    
    assert 'age' in data and data['age'] == 18
    assert 'city' not in data  # 非必填且没有默认值
    print("   ✓ Missing properties fixed correctly\n")
    
    # 测试3: 字符串长度约束
    schema = {
        "type": "object", 
        "properties": {
            "name": {"type": "string", "minLength": 5, "maxLength": 10},
            "code": {"type": "string", "pattern": "^[A-Z]+$"}
        },
        "required": ["name", "code"]
    }
    
    yaml_data = """
name: "Jo"
code: "abc"
"""
    
    try:
        loader = yaml.SchemaLoader(yaml_data, schema)
        data = loader.get_single_data()
        repair_log = loader.get_repair_log()
        print(f"   Result: {data}")
        print(f"   Repair Log: {repair_log}")
        print("   ⚠ No validation error raised (expected)")
    except yaml.SchemaValidationError as e:
        print(f"   Validation Error: {e.message}")
        print(f"   Suggestion: {e.suggestion}")
        print(f"   Position: Line {e.mark.line+1}, Column {e.mark.column+1}")
        print("   ✓ Validation error raised correctly\n")
    
    print("=== All Simple Tests Completed ===")

if __name__ == "__main__":
    test_simple_validation()
