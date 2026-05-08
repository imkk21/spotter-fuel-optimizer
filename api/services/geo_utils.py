import math


def haversine_distance(lat1, lon1, lat2, lon2):
    """
    Great-circle distance between two points on a sphere.
    """
    R = 3958.8  # Earth radius in miles

    lat1_r, lat2_r = math.radians(lat1), math.radians(lat2)
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)

    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(lat1_r) * math.cos(lat2_r) * math.sin(dlon / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    return R * c


def point_to_segment_distance(px, py, ax, ay, bx, by):
    """
    Calculates the shortest distance from a point to a line segment.
    """
    abx = bx - ax
    aby = by - ay
    apx = px - ax
    apy = py - ay

    ab_sq = abx * abx + aby * aby
    if ab_sq == 0:
        return haversine_distance(px, py, ax, ay)

    t = (apx * abx + apy * aby) / ab_sq
    t = max(0.0, min(1.0, t))

    closest_x = ax + t * abx
    closest_y = ay + t * aby

    return haversine_distance(px, py, closest_x, closest_y)


def project_stop_onto_route(stop_lat, stop_lon, route_coords, cumulative_miles):
    """
    Finds the mile-marker on the route closest to the given coordinates.
    """
    min_dist = float('inf')
    best_mile = 0

    for i in range(len(route_coords) - 1):
        a_lat, a_lon = route_coords[i][1], route_coords[i][0]
        b_lat, b_lon = route_coords[i + 1][1], route_coords[i + 1][0]

        abx = b_lon - a_lon
        aby = b_lat - a_lat
        apx = stop_lon - a_lon
        apy = stop_lat - a_lat

        ab_sq = abx * abx + aby * aby
        if ab_sq == 0:
            t = 0
        else:
            t = max(0.0, min(1.0, (apx * abx + apy * aby) / ab_sq))

        closest_lat = a_lat + t * aby
        closest_lon = a_lon + t * abx
        dist = haversine_distance(stop_lat, stop_lon, closest_lat, closest_lon)

        if dist < min_dist:
            min_dist = dist
            seg_miles = cumulative_miles[i + 1] - cumulative_miles[i]
            best_mile = cumulative_miles[i] + t * seg_miles

    return best_mile, min_dist


def compute_cumulative_miles(route_coords):
    """
    Calculates distance along a series of points.
    """
    miles = [0.0]
    for i in range(1, len(route_coords)):
        prev_lat, prev_lon = route_coords[i - 1][1], route_coords[i - 1][0]
        curr_lat, curr_lon = route_coords[i][1], route_coords[i][0]
        seg_dist = haversine_distance(prev_lat, prev_lon, curr_lat, curr_lon)
        miles.append(miles[-1] + seg_dist)
    return miles


def bounding_box_filter(route_coords, buffer_deg=0.5):
    """
    Defines a search area around the route coordinates.
    """
    lats = [c[1] for c in route_coords]
    lons = [c[0] for c in route_coords]

    return (
        min(lats) - buffer_deg,
        max(lats) + buffer_deg,
        min(lons) - buffer_deg,
        max(lons) + buffer_deg,
    )
