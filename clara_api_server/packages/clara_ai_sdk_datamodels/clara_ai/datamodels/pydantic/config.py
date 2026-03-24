"""This module provides configuration dictionaries for Pydantic models used in the application.

The configurations defined here are used to customize the behavior of Pydantic models, such as allowing arbitrary types, enabling validation during attribute assignment, and forbidding extra attributes.

Important Classes:
    None

Important Functions:
    None

Example Usage:
    from common.pydantic_models.config import model_config, validate_call_config

    class MyModel(BaseModel):
        class Config:
            arbitrary_types_allowed = model_config['arbitrary_types_allowed']
            validate_assignment = model_config['validate_assignment']
            extra = model_config['extra']
"""

validate_call_config = {
    'arbitrary_types_allowed': True,
    'check_types': True,
    'extra': 'forbid',
    'strict': False
}
"""
Configuration dictionary for validating call configurations.

Attributes:
    arbitrary_types_allowed (bool): Allow arbitrary types.
    check_types (bool): Enable type checking.
    extra (str): Forbid extra attributes.
    strict (bool): Disable strict mode.
"""

model_config = {
    "from_attributes": True,  # Allows creating models from objects or dictionaries with attributes
    "validate_assignment": True,  # Enables validation during attribute assignment
    "arbitrary_types_allowed": True,  # Allow arbitrary types
    "populate_by_name": True,
    "extra": "forbid",
}
"""
Configuration dictionary for Pydantic models.

Attributes:
    from_attributes (bool): Allows creating models from objects or dictionaries with attributes.
    validate_assignment (bool): Enables validation during attribute assignment.
    arbitrary_types_allowed (bool): Allow arbitrary types.
    populate_by_name (bool): Populate fields by name.
    extra (str): Forbid extra attributes.
"""

__all__ = [
    'model_config',
    'validate_call_config',
]
