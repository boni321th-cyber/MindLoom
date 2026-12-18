"""Unified Geography engine with coordinate and geospatial calculations.

No hardcoded place database, chapter list or sample geographic facts are bundled.
"""
from __future__ import annotations

import math
from typing import Callable

from src.engines.demand_driven_subject_engine import CapabilitySpec
from src.engines.source_grounded_subject_engine import SourceGroundedSubjectEngine

_EARTH_RADIUS_M = 6_371_008.8


def _coordinate(lat: object, lon: object) -> tuple[float, float]:
    if any(isinstance(value, bool) or not isinstance(value, (int, float))
           for value in (lat, lon)):
        raise ValueError("coordinates_must_be_numeric")
    latitude, longitude = float(lat), float(lon)
    if not math.isfinite(latitude) or not math.isfinite(longitude):
        raise ValueError("coordinates_must_be_finite")
    if not -90 <= latitude <= 90 or not -180 <= longitude <= 180:
        raise ValueError("coordinates_out_of_range")
    return math.radians(latitude), math.radians(longitude)


def _distance(payload: dict) -> dict:
    try:
        lat1, lon1 = _coordinate(payload["lat1"], payload["lon1"])
        lat2, lon2 = _coordinate(payload["lat2"], payload["lon2"])
        dlon = lon2 - lon1
        sin_lat1, sin_lat2 = math.sin(lat1), math.sin(lat2)
        cos_lat1, cos_lat2 = math.cos(lat1), math.cos(lat2)
        sin_dlon, cos_dlon = math.sin(dlon), math.cos(dlon)
        # atan2(cross-product norm, dot product) remains well-conditioned
        # near both zero distance and antipodal separation; haversine loses
        # angular resolution as its intermediate rounds to exactly one.
        cross_x = -sin_lat1 * cos_lat2 * sin_dlon
        cross_y = sin_lat1 * cos_lat2 * cos_dlon - cos_lat1 * sin_lat2
        cross_z = cos_lat1 * cos_lat2 * sin_dlon
        cross_norm = math.hypot(cross_x, cross_y, cross_z)
        dot = sin_lat1 * sin_lat2 + cos_lat1 * cos_lat2 * cos_dlon
        central = math.atan2(cross_norm, dot)
        bearing = (math.degrees(math.atan2(
            sin_dlon * cos_lat2,
            cos_lat1 * sin_lat2 - sin_lat1 * cos_lat2 * cos_dlon
        )) + 360) % 360
        return {
            "ok": True, "great_circle_distance_m": _EARTH_RADIUS_M * central,
            "great_circle_distance_km": _EARTH_RADIUS_M * central / 1000,
            # A spherical antipode has no unique initial great-circle bearing.
            "initial_bearing_deg": (
                bearing if 1e-12 < central < math.pi - 1e-12 else None
            ),
            "model": "spherical Earth; atan2 of 3D unit-vector cross/dot products; mean Earth radius 6,371,008.8 m",
        }
    except (KeyError, TypeError, ValueError, OverflowError):
        return {"ok": False, "error": "invalid_geographic_coordinates"}


def _coordinate_degrees(lat: object, lon: object) -> tuple[float, float]:
    _coordinate(lat, lon)  # shared strict type, finite and range validation
    return float(lat), float(lon)


def _ellipsoidal_distance(payload: dict) -> dict:
    try:
        from geographiclib.geodesic import Geodesic
    except ImportError:
        return {"ok": False, "error": "geographiclib_not_installed",
                "dependency": "requirements-optional/geospatial.txt"}
    try:
        lat1, lon1 = _coordinate_degrees(payload["lat1"], payload["lon1"])
        lat2, lon2 = _coordinate_degrees(payload["lat2"], payload["lon2"])
        result = Geodesic.WGS84.Inverse(lat1, lon1, lat2, lon2)
        distance = float(result["s12"])
        bearing = float(result["azi1"]) % 360 if distance > 1e-9 else None
        if not math.isfinite(distance) or (bearing is not None and not math.isfinite(bearing)):
            raise ValueError("non_finite_geodesic_result")
        return {
            "ok": True, "geodesic_distance_m": distance,
            "geodesic_distance_km": distance / 1000,
            "initial_bearing_deg": bearing,
            "model": "WGS84 ellipsoidal geodesic (GeographicLib / Karney algorithm)",
        }
    except (KeyError, TypeError, ValueError, OverflowError):
        return {"ok": False, "error": "invalid_geographic_coordinates"}


def _ellipsoidal_polygon_area(payload: dict) -> dict:
    try:
        from geographiclib.geodesic import Geodesic
    except ImportError:
        return {"ok": False, "error": "geographiclib_not_installed",
                "dependency": "requirements-optional/geospatial.txt"}
    try:
        points = payload["coordinates"]
        if not isinstance(points, (list, tuple)) or len(points) < 3 or len(points) > 10000:
            raise ValueError("invalid_vertex_count")
        if any(not isinstance(point, (list, tuple)) or len(point) != 2 for point in points):
            raise ValueError("each_vertex_must_be_lat_lon_pair")
        coords = [_coordinate_degrees(point[0], point[1]) for point in points]
        if coords[0] == coords[-1]:
            coords = coords[:-1]
        if len(set(coords)) < 3 or len(set(coords)) != len(coords) or any(
                a == b for a, b in zip(coords, coords[1:])):
            raise ValueError("polygon_vertices_must_be_unique_and_non_adjacent")
        polygon = Geodesic.WGS84.Polygon()
        for latitude, longitude in coords:
            polygon.AddPoint(latitude, longitude)
        vertex_count, perimeter_m, signed_area_m2 = polygon.Compute(False, True)
        area = abs(float(signed_area_m2))
        if (vertex_count < 3 or not all(math.isfinite(float(v))
                for v in (perimeter_m, signed_area_m2, area)) or area <= 1.0):
            raise ValueError("degenerate_polygon")
        return {
            "ok": True, "area_m2": area, "area_km2": area / 1_000_000,
            "perimeter_m": float(perimeter_m),
            "model": "WGS84 ellipsoidal polygon area (GeographicLib)",
            "limitations": "Self-intersections are accumulated algebraically by GeographicLib; this is not a polygon topology validator.",
        }
    except (KeyError, TypeError, ValueError, IndexError, OverflowError):
        return {"ok": False, "error": "invalid_polygon_coordinates"}


def _polygon_area(payload: dict) -> dict:
    try:
        points = payload["coordinates"]
        if not isinstance(points, (list, tuple)) or len(points) < 3 or len(points) > 10000:
            raise ValueError
        if any(not isinstance(point, (list, tuple)) or len(point) != 2 for point in points):
            raise ValueError("each_vertex_must_be_lat_lon_pair")
        coords = [_coordinate(point[0], point[1]) for point in points]
        if coords[0] != coords[-1]:
            coords.append(coords[0])
        vertices = coords[:-1]
        if len(set(vertices)) < 3 or len(set(vertices)) != len(vertices) or any(
                a == b for a, b in zip(coords, coords[1:])):
            raise ValueError("polygon_vertices_must_be_unique_and_non_adjacent")
        total = 0.0
        for (lat1, lon1), (lat2, lon2) in zip(coords, coords[1:]):
            delta_lon = (lon2 - lon1 + math.pi) % (2 * math.pi) - math.pi
            total += delta_lon * (2 + math.sin(lat1) + math.sin(lat2))
        area = abs(total) * (_EARTH_RADIUS_M ** 2) / 2
        sphere_area = 4 * math.pi * (_EARTH_RADIUS_M ** 2)
        area = min(area, sphere_area - area)
        if not math.isfinite(area) or area <= 1.0:
            raise ValueError("degenerate_polygon")
        return {"ok": True, "area_m2": area, "area_km2": area / 1_000_000,
                "model": "spherical polygon area; coordinates are [latitude, longitude]"}
    except (KeyError, TypeError, ValueError, IndexError, OverflowError):
        return {"ok": False, "error": "invalid_polygon_coordinates"}


class GeographyEngine(SourceGroundedSubjectEngine):
    """One Geography engine; source knowledge and general geospatial calculations."""

    def __init__(self, *, reviewer_authorizer: Callable[[str, str, bool, str], bool] | None = None) -> None:
        super().__init__(
            "geography", "Geography", version="1.1.0",
            reviewer_authorizer=reviewer_authorizer,
        )
        self.declare_capability(CapabilitySpec(
            "great_circle_distance", "Calculate spherical great-circle distance and initial bearing using a stable vector-angle formulation",
            lambda: _distance, ("lat1", "lon1", "lat2", "lon2"), version="1.0.0"))
        self.declare_capability(CapabilitySpec(
            "spherical_polygon_area", "Calculate the area of a geographic polygon",
            lambda: _polygon_area, ("coordinates",), version="1.0.0"))
        self.declare_capability(CapabilitySpec(
            "ellipsoidal_geodesic_distance", "Calculate WGS84 ellipsoidal distance and initial bearing",
            lambda: _ellipsoidal_distance, ("lat1", "lon1", "lat2", "lon2"), version="1.0.0"))
        self.declare_capability(CapabilitySpec(
            "ellipsoidal_polygon_area", "Calculate geographic polygon area on the WGS84 ellipsoid",
            lambda: _ellipsoidal_polygon_area, ("coordinates",), version="1.0.0"))


def create_engine() -> GeographyEngine:
    return GeographyEngine()
