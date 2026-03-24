"""This module defines types for representing coordinates in various forms.

The module provides type aliases for:
- CoordinatePoint: A dictionary representing a single coordinate point with string keys and float values.
- Coordinate4Corners: A tuple representing four coordinate points, typically the corners of a rectangle.
- CoordinatePointList: A list of coordinate points.

Example usage:
    from coordinate_types import CoordinatePoint, Coordinate4Corners, CoordinatePointList

    point: CoordinatePoint = {"x": 1.0, "y": 2.0}
    corners: Coordinate4Corners = (point, point, point, point)
    points: CoordinatePointList = [point, point]
"""
from beartype.typing import Dict, List, Tuple

__all__ = [
    'CoordinatePoint',
    'Coordinate4Corners',
    'CoordinatePointList'
]

CoordinatePoint = Dict[str, float]
"""
A type alias for a dictionary representing a coordinate point.

Attributes:
    key (str): The name of the coordinate (e.g., 'x', 'y').
    value (float): The value of the coordinate.

Example usage:
    point: CoordinatePoint = {"x": 1.0, "y": 2.0}
"""

Coordinate4Corners = Tuple[CoordinatePoint, CoordinatePoint, CoordinatePoint, CoordinatePoint]
"""
A type alias for a tuple representing four coordinate points.

Attributes:
    corner1 (CoordinatePoint): The first corner point.
    corner2 (CoordinatePoint): The second corner point.
    corner3 (CoordinatePoint): The third corner point.
    corner4 (CoordinatePoint): The fourth corner point.

Example usage:
    point: CoordinatePoint = {"x": 1.0, "y": 2.0}
    corners: Coordinate4Corners = (point, point, point, point)
"""

CoordinatePointList = List[CoordinatePoint]
"""
A type alias for a list of coordinate points.

Attributes:
    points (List[CoordinatePoint]): A list of coordinate points.

Example usage:
    point: CoordinatePoint = {"x": 1.0, "y": 2.0}
    points: CoordinatePointList = [point, point]
"""
