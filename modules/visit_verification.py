import math


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371000.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return r * 2 * math.atan2(math.sqrt(a), math.sqrt(max(0, 1 - a)))


def verification_status(device_lat, device_lon, outlet_lat, outlet_lon, radius_m=250):
    if device_lat is None or device_lon is None:
        return "Location Unavailable", None
    if outlet_lat is None or outlet_lon is None:
        return "Coordinates Missing", None
    distance = haversine_m(float(device_lat), float(device_lon), float(outlet_lat), float(outlet_lon))
    return ("Location Verified" if distance <= radius_m else "Location Outside Radius"), distance
