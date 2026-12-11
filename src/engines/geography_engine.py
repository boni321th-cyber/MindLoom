"""Geography calculations from explicitly supplied geographic coordinates.

Computes great-circle distance and initial bearing with the haversine formula.
It does not geocode place names, infer missing coordinates, or model road routes.
"""
from __future__ import annotations
import math
import re

_EARTH_MEAN_RADIUS_KM = 6371.0088
_NUMBER = r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)"


class GeographyEngine:
    def execute(self, question: str) -> dict:
        text = str(question or "").strip()
        if not re.search(r"(coordinate|coordinates|latitude|longitude|অক্ষাংশ|দ্রাঘিমাংশ|স্থানাঙ্ক)", text, re.I):
            return {"ok": False, "operation": "coordinate_distance",
                    "error": "দুটি স্থানের latitude ও longitude স্পষ্টভাবে দাও।"}
        values = re.findall(_NUMBER, text)
        if len(values) < 4:
            return {"ok": False, "operation": "coordinate_distance",
                    "error": "দুটি coordinate pair দরকার: latitude, longitude এবং latitude, longitude।"}
        try:
            lat1, lon1, lat2, lon2 = map(float, values[:4])
        except ValueError:
            return {"ok": False, "operation": "coordinate_distance", "error": "Coordinate সংখ্যা বৈধ নয়।"}
        if not (-90 <= lat1 <= 90 and -90 <= lat2 <= 90 and -180 <= lon1 <= 180 and -180 <= lon2 <= 180):
            return {"ok": False, "operation": "coordinate_distance", "error": "Latitude −90..90 এবং longitude −180..180-এর মধ্যে হতে হবে।"}
        phi1, phi2 = math.radians(lat1), math.radians(lat2)
        dphi, dlambda = math.radians(lat2-lat1), math.radians(lon2-lon1)
        a = math.sin(dphi/2)**2 + math.cos(phi1)*math.cos(phi2)*math.sin(dlambda/2)**2
        a = min(1.0, max(0.0, a))
        central = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
        distance = _EARTH_MEAN_RADIUS_KM * central
        y = math.sin(dlambda) * math.cos(phi2)
        x = math.cos(phi1)*math.sin(phi2) - math.sin(phi1)*math.cos(phi2)*math.cos(dlambda)
        bearing = (math.degrees(math.atan2(y, x)) + 360) % 360 if distance > 1e-12 else None
        return {
            "ok": True, "operation": "coordinate_distance",
            "result": {
                "coordinates": [[lat1, lon1], [lat2, lon2]],
                "great_circle_distance_km": distance,
                "initial_bearing_degrees": bearing,
                "earth_mean_radius_km": _EARTH_MEAN_RADIUS_KM,
                "method": "haversine",
            },
            "steps": [
                "Read the two explicitly supplied latitude/longitude pairs.",
                "Convert angular differences from degrees to radians.",
                "Apply the haversine formula to obtain the central angle.",
                "Multiply the central angle by the mean Earth radius for great-circle distance."
            ]
        }
