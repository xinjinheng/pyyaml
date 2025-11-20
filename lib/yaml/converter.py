__all__ = ['Converter', 'ConversionError', 'FormatConverter']

from .nodes import *
from .dumper import Dumper
from .loader import Loader
import json
import xml.etree.ElementTree as ET
import csv
import io

class ConversionError(Exception):
    pass

class Converter:
    """
    Base converter class for YAML format conversions.
    """
    def __init__(self):
        self.mapping_rules = {}
    
    def add_mapping_rule(self, source_format, target_format, rule_func):
        """
        Add a mapping rule between formats.
        """
        key = (source_format, target_format)
        if key not in self.mapping_rules:
            self.mapping_rules[key] = []
        self.mapping_rules[key].append(rule_func)
    
    def convert(self, source_data, source_format, target_format, **kwargs):
        """
        Convert data between formats.
        """
        key = (source_format, target_format)
        if key not in self.mapping_rules:
            raise ConversionError(f"No conversion rule from {source_format} to {target_format}")
        
        data = source_data
        for rule_func in self.mapping_rules[key]:
            data = rule_func(data, **kwargs)
        
        return data

class FormatConverter(Converter):
    """
    Format converter for YAML <-> JSON/XML/Protobuf/CSV.
    """
    def __init__(self):
        super().__init__()
        self._register_default_rules()
    
    def _register_default_rules(self):
        """
        Register default conversion rules.
        """
        # YAML to JSON
        self.add_mapping_rule('yaml', 'json', self._yaml_to_json)
        
        # JSON to YAML
        self.add_mapping_rule('json', 'yaml', self._json_to_yaml)
        
        # YAML to XML
        self.add_mapping_rule('yaml', 'xml', self._yaml_to_xml)
        
        # XML to YAML
        self.add_mapping_rule('xml', 'yaml', self._xml_to_yaml)
        
        # YAML to CSV
        self.add_mapping_rule('yaml', 'csv', self._yaml_to_csv)
        
        # CSV to YAML
        self.add_mapping_rule('csv', 'yaml', self._csv_to_yaml)
    
    def _yaml_to_json(self, yaml_data, **kwargs):
        """
        Convert YAML data to JSON.
        """
        if isinstance(yaml_data, (str, bytes)):
            # Parse YAML first
            from yaml import load
            yaml_obj = load(yaml_data, Loader=Loader)
        else:
            yaml_obj = yaml_data
        
        return json.dumps(yaml_obj, **kwargs)
    
    def _json_to_yaml(self, json_data, **kwargs):
        """
        Convert JSON data to YAML.
        """
        if isinstance(json_data, (str, bytes)):
            # Parse JSON first
            json_obj = json.loads(json_data)
        else:
            json_obj = json_data
        
        from yaml import dump
        return dump(json_obj, **kwargs)
    
    def _yaml_to_xml(self, yaml_data, root_tag='root', **kwargs):
        """
        Convert YAML data to XML.
        """
        if isinstance(yaml_data, (str, bytes)):
            from yaml import load
            yaml_obj = load(yaml_data, Loader=Loader)
        else:
            yaml_obj = yaml_data
        
        root = ET.Element(root_tag)
        self._yaml_obj_to_xml(yaml_obj, root)
        
        return ET.tostring(root, encoding='utf-8', **kwargs).decode('utf-8')
    
    def _yaml_obj_to_xml(self, yaml_obj, parent_elem):
        """
        Convert YAML object to XML elements recursively.
        """
        if isinstance(yaml_obj, dict):
            for key, value in yaml_obj.items():
                elem = ET.SubElement(parent_elem, key)
                self._yaml_obj_to_xml(value, elem)
        
        elif isinstance(yaml_obj, list):
            for item in yaml_obj:
                elem = ET.SubElement(parent_elem, 'item')
                self._yaml_obj_to_xml(item, elem)
        
        else:
            parent_elem.text = str(yaml_obj)
    
    def _xml_to_yaml(self, xml_data, **kwargs):
        """
        Convert XML data to YAML.
        """
        if isinstance(xml_data, (str, bytes)):
            root = ET.fromstring(xml_data)
        else:
            root = xml_data
        
        yaml_obj = self._xml_elem_to_yaml(root)
        
        from yaml import dump
        return dump(yaml_obj, **kwargs)
    
    def _xml_elem_to_yaml(self, elem):
        """
        Convert XML element to YAML object recursively.
        """
        children = list(elem)
        
        if not children:
            return elem.text or ''
        
        # Check if all children have the same tag
        child_tags = [child.tag for child in children]
        if len(set(child_tags)) == 1:
            # List of items
            return [self._xml_elem_to_yaml(child) for child in children]
        
        # Mixed tags - create a dict
        result = {}
        for child in children:
            if child.tag in result:
                # Convert to list if tag appears multiple times
                if not isinstance(result[child.tag], list):
                    result[child.tag] = [result[child.tag]]
                result[child.tag].append(self._xml_elem_to_yaml(child))
            else:
                result[child.tag] = self._xml_elem_to_yaml(child)
        
        return result
    
    def _yaml_to_csv(self, yaml_data, **kwargs):
        """
        Convert YAML data to CSV.
        """
        if isinstance(yaml_data, (str, bytes)):
            from yaml import load
            yaml_obj = load(yaml_data, Loader=Loader)
        else:
            yaml_obj = yaml_data
        
        if not isinstance(yaml_obj, list):
            raise ConversionError("YAML to CSV conversion requires a list of dictionaries")
        
        if not yaml_obj:
            return ''
        
        # Get all unique keys
        fieldnames = set()
        for item in yaml_obj:
            if isinstance(item, dict):
                fieldnames.update(item.keys())
        fieldnames = sorted(fieldnames)
        
        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=fieldnames, **kwargs)
        writer.writeheader()
        writer.writerows(yaml_obj)
        
        return output.getvalue()
    
    def _csv_to_yaml(self, csv_data, **kwargs):
        """
        Convert CSV data to YAML.
        """
        if isinstance(csv_data, bytes):
            csv_data = csv_data.decode('utf-8')
        
        if isinstance(csv_data, str):
            csv_data = io.StringIO(csv_data)
        
        reader = csv.DictReader(csv_data, **kwargs)
        yaml_obj = list(reader)
        
        from yaml import dump
        return dump(yaml_obj, **kwargs)
    
    def yaml_to_protobuf(self, yaml_data, proto_schema, **kwargs):
        """
        Convert YAML to Protobuf (requires protobuf library).
        """
        try:
            from google.protobuf.json_format import ParseDict
        except ImportError:
            raise ConversionError("Protobuf conversion requires google.protobuf library")
        
        if isinstance(yaml_data, (str, bytes)):
            from yaml import load
            yaml_obj = load(yaml_data, Loader=Loader)
        else:
            yaml_obj = yaml_data
        
        return ParseDict(yaml_obj, proto_schema(), **kwargs)
    
    def protobuf_to_yaml(self, proto_data, **kwargs):
        """
        Convert Protobuf to YAML (requires protobuf library).
        """
        try:
            from google.protobuf.json_format import MessageToDict
        except ImportError:
            raise ConversionError("Protobuf conversion requires google.protobuf library")
        
        json_obj = MessageToDict(proto_data, **kwargs)
        
        from yaml import dump
        return dump(json_obj, **kwargs)
