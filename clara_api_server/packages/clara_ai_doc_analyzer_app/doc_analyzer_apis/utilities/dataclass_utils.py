from dataclasses import asdict, dataclass, is_dataclass
from typing import List, get_origin, get_args

def dataclass_to_dict(obj):
    if is_dataclass(obj):
        result = {}
        for key, value in asdict(obj).items():
            if is_dataclass(value):
                result[key] = dataclass_to_dict(value)
            elif isinstance(value, list):
                result[key] = [dataclass_to_dict(item) if is_dataclass(item) else item for item in value]
            else:
                result[key] = value
        return result
    else:
        raise TypeError("Provided object is not a dataclass instance")
    

def dict_to_dataclass(dataclass_type, data):
    if is_dataclass(dataclass_type):
        result = {}
        for key, value in data.items():
            # Check if the key exists in the dataclass fields
            if key in dataclass_type.__dataclass_fields__:
                field_type = dataclass_type.__dataclass_fields__[key].type  # Get field type
                
                # If the field is a dataclass, recurse
                if is_dataclass(field_type):
                    result[key] = dict_to_dataclass(field_type, value)
                
                # If the field is a list, check if it's a List[SomeDataclass]
                elif get_origin(field_type) is list:  # Check if the field is a list (generic)
                    list_item_type = get_args(field_type)[0]  # Get type of list elements
                    if get_origin(list_item_type) is list:
                        list_sublist_type = get_args(list_item_type)[0]
                        result[key] = [
                            [dict_to_dataclass(list_sublist_type, item) if is_dataclass(list_sublist_type) else item
                             for item in sublist]
                            for sublist in value
                        ]
                    
                    else:
                        result[key] = [
                            dict_to_dataclass(list_item_type, item) if is_dataclass(list_item_type) else item
                            for item in value
                        ]
                else:
                    result[key] = value  # Directly assign the value for non-dataclass fields
        return dataclass_type(**result)  # Return the dataclass instance created
    else:
        raise TypeError("Provided class is not a dataclass")