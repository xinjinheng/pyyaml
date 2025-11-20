#!/usr/bin/env python3
"""
Test file for new PyYAML features
"""

import yaml
import json
import xml.etree.ElementTree as ET
import io

# Test 1: Context-aware Validation Engine
print("=== Test 1: Context-aware Validation Engine ===")

test_yaml_1 = """
- type: user
  name: John Doe
  email: john@example.com
  permissions: [read, write]
- type: device
  name: Sensor 1
  hardware_id: 550e8400-e29b-41d4-a716-446655440000
  firmware_version: 1.2.3
"""

try:
    # Create a context-aware validator
    validator = yaml.ContextAwareValidator()
    validator.enable_all_builtin_rules()
    
    # Parse YAML and get nodes
    from yaml import compose_all
    nodes = list(compose_all(test_yaml_1, Loader=yaml.Loader))
    
    # Validate each document
    for i, node in enumerate(nodes):
        validator.validate(node)
        print(f"✓ Document {i+1} passed validation")
        
except Exception as e:
    print(f"✗ Validation failed: {e}")

# Test 2: Incremental Sync and Conflict Resolution
print("\n=== Test 2: Incremental Sync and Conflict Resolution ===")

base_yaml = """
name: Test Document
version: 1.0
data:
  key1: value1
  key2: value2
"""

left_yaml = """
name: Test Document
version: 1.1
data:
  key1: updated_value1
  key3: new_value3
"""

right_yaml = """
name: Test Document
version: 1.2
data:
  key1: different_value1
  key4: new_value4
"""

try:
    # Parse all versions
    base_node = yaml.compose(base_yaml, Loader=yaml.Loader)
    left_node = yaml.compose(left_yaml, Loader=yaml.Loader)
    right_node = yaml.compose(right_yaml, Loader=yaml.Loader)
    
    # Create sync engine
    sync_engine = yaml.SyncEngine()
    
    # Compute diffs
    base_left_diff = sync_engine.diff(base_node, left_node)
    base_right_diff = sync_engine.diff(base_node, right_node)
    
    print(f"Base -> Left: {len(base_left_diff.additions)} additions, {len(base_left_diff.deletions)} deletions, {len(base_left_diff.modifications)} modifications")
    print(f"Base -> Right: {len(base_right_diff.additions)} additions, {len(base_right_diff.deletions)} deletions, {len(base_right_diff.modifications)} modifications")
    
    # Merge
    merged_node, conflicts = sync_engine.merge(base_node, left_node, right_node)
    
    if conflicts:
        print(f"Conflicts found: {len(conflicts)}")
        for conflict in conflicts:
            print(f"  Conflict at {'/'.join(map(str, conflict.path))}: {conflict.conflict_type}")
    else:
        print("✓ Merge completed without conflicts")
        
except Exception as e:
    print(f"✗ Sync test failed: {e}")

# Test 3: Multi-format Conversion
print("\n=== Test 3: Multi-format Conversion ===")

test_yaml_3 = """
name: John
age: 30
address:
  street: 123 Main St
  city: Anytown
  zip: 12345
"""

try:
    converter = yaml.FormatConverter()
    
    # YAML to JSON
    json_output = converter.convert(test_yaml_3, 'yaml', 'json', indent=2)
    print("✓ YAML to JSON conversion successful")
    print(json_output[:100] + "...")
    
    # JSON to YAML
    yaml_output = converter.convert(json_output, 'json', 'yaml')
    print("✓ JSON to YAML conversion successful")
    print(yaml_output[:100] + "...")
    
    # YAML to XML
    xml_output = converter.convert(test_yaml_3, 'yaml', 'xml', root_tag='person')
    print("✓ YAML to XML conversion successful")
    print(xml_output[:100] + "...")
    
except Exception as e:
    print(f"✗ Conversion test failed: {e}")

# Test 4: Safe Parsing and Sandbox
print("\n=== Test 4: Safe Parsing and Sandbox ===")

safe_yaml = """
name: Safe Document
data:
  value: 123
  list: [1, 2, 3]
"""

unsafe_yaml = """
!!python/object/apply:os.system ["echo unsafe"]
"""

try:
    # Safe parsing
    safe_data = yaml.load(safe_yaml, Loader=yaml.SafeParser)
    print("✓ Safe YAML parsed successfully")
    print(f"  Data: {safe_data}")
    
    # Try unsafe YAML (should fail)
    unsafe_data = yaml.load(unsafe_yaml, Loader=yaml.SafeParser)
    print("✗ Unsafe YAML should have failed but didn't")
    
except Exception as e:
    print(f"✓ Unsafe YAML correctly blocked: {type(e).__name__}")

# Test 5: YAML Optimization
print("\n=== Test 5: YAML Optimization ===")

test_yaml_5 = """
---
name: Document 1
metadata:
  version: 1.0
  author: John
  
data:
  items:
    - id: 1
      name: Item 1
    - id: 2
      name: Item 2
    - id: 3
      name: Item 3
  
---
name: Document 2
metadata:
  version: 1.0
  author: John
  
data:
  items:
    - id: 1
      name: Item 1
    - id: 2
      name: Item 2
    - id: 3
      name: Item 3
"""

try:
    optimizer = yaml.get_default_optimizer()
    optimized_yaml, result = optimizer.optimize(test_yaml_5, indent=2)
    
    print(f"✓ Optimization completed")
    print(f"  Original size: {result.original_size} bytes")
    print(f"  Optimized size: {result.optimized_size} bytes")
    print(f"  Redundant nodes removed: {result.redundant_nodes_removed}")
    print(f"  Duplicates merged: {result.duplicates_merged}")
    
    # Test refactoring
    test_list = [
        {"type": "user", "name": "John"},
        {"type": "user", "name": "Jane"},
        {"type": "device", "name": "Sensor"}
    ]
    
    refactored = optimizer.refactor_by_field(test_list, "type")
    print(f"✓ Refactoring by field successful: {refactored}")
    
except Exception as e:
    print(f"✗ Optimization test failed: {e}")

print("\n=== All Tests Completed ===")
