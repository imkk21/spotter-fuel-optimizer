from django.conf import settings
from api.models import FuelStop
from api.services.geo_utils import (
    bounding_box_filter,
    compute_cumulative_miles,
    project_stop_onto_route,
)


class FuelOptimizer:
    """
    Handles fuel stop selection logic for a given route.
    """

    def __init__(
        self,
        vehicle_range=None,
        mpg=None,
        corridor_miles=None,
    ):
        self.vehicle_range = vehicle_range or settings.VEHICLE_RANGE_MILES
        self.mpg = mpg or settings.MPG
        self.corridor_miles = corridor_miles or settings.ROUTE_CORRIDOR_MILES

    def find_stops_near_route(self, route_coords):
        """
        Retrieves fuel stops located within the specified distance from the route.
        """
        min_lat, max_lat, min_lon, max_lon = bounding_box_filter(route_coords)

        stops = FuelStop.objects.filter(
            latitude__isnull=False,
            longitude__isnull=False,
            latitude__gte=min_lat,
            latitude__lte=max_lat,
            longitude__gte=min_lon,
            longitude__lte=max_lon,
        )

        if not stops.exists():
            return []

        cumulative_miles = compute_cumulative_miles(route_coords)

        # Simplify route for calculation efficiency
        step = max(1, len(route_coords) // 500)
        simplified_coords = route_coords[::step]
        if route_coords[-1] != simplified_coords[-1]:
            simplified_coords.append(route_coords[-1])
        simplified_cumulative = compute_cumulative_miles(simplified_coords)

        nearby_stops = []
        for stop in stops:
            mile_marker, dist_from_route = project_stop_onto_route(
                stop.latitude,
                stop.longitude,
                simplified_coords,
                simplified_cumulative,
            )

            if dist_from_route <= self.corridor_miles:
                nearby_stops.append({
                    "id": stop.id,
                    "opis_id": stop.opis_id,
                    "name": stop.name,
                    "address": stop.address,
                    "city": stop.city,
                    "state": stop.state,
                    "price_per_gallon": stop.retail_price,
                    "lat": stop.latitude,
                    "lng": stop.longitude,
                    "route_mile": mile_marker,
                    "distance_from_route": dist_from_route,
                })

        nearby_stops.sort(key=lambda s: s["route_mile"])

        # Deduplicate results per station
        seen_opis = {}
        for stop in nearby_stops:
            oid = stop["opis_id"]
            if oid not in seen_opis or stop["price_per_gallon"] < seen_opis[oid]["price_per_gallon"]:
                seen_opis[oid] = stop
        
        return sorted(seen_opis.values(), key=lambda s: s["route_mile"])

    def optimize(self, route_coords, total_distance_miles):
        """
        Selects the most cost-effective fuel stops along the route.
        """
        nearby_stops = self.find_stops_near_route(route_coords)

        if not nearby_stops:
            return {
                "fuel_stops": [],
                "total_fuel_gallons": total_distance_miles / self.mpg,
                "total_fuel_cost": 0,
            }

        selected_stops = []
        current_mile = 0.0
        remaining_range = self.vehicle_range

        while current_mile + remaining_range < total_distance_miles:
            reachable = [
                s for s in nearby_stops
                if current_mile < s["route_mile"] <= current_mile + remaining_range
            ]

            if not reachable:
                ahead = [s for s in nearby_stops if s["route_mile"] > current_mile]
                if ahead:
                    forced = ahead[0]
                    distance_to_stop = forced["route_mile"] - current_mile
                    gallons = distance_to_stop / self.mpg
                    selected_stops.append({
                        **forced,
                        "gallons_purchased": round(gallons, 2),
                        "cost": round(gallons * forced["price_per_gallon"], 2),
                        "fill_type": "forced",
                    })
                    current_mile = forced["route_mile"]
                    remaining_range = self.vehicle_range
                    continue
                else:
                    break

            cheapest_reachable = min(reachable, key=lambda s: s["price_per_gallon"])

            # Check for cheaper options further along
            beyond = [
                s for s in nearby_stops
                if s["route_mile"] > current_mile + remaining_range
                and s["price_per_gallon"] < cheapest_reachable["price_per_gallon"]
            ]

            chosen_stop = cheapest_reachable

            if beyond:
                next_cheaper = beyond[0]
                distance_to_chosen = chosen_stop["route_mile"] - current_mile
                distance_chosen_to_next = next_cheaper["route_mile"] - chosen_stop["route_mile"]

                if distance_chosen_to_next <= self.vehicle_range:
                    fill_range = max(0, distance_chosen_to_next - (remaining_range - distance_to_chosen))
                    gallons_needed = fill_range / self.mpg

                    if gallons_needed > 0:
                        selected_stops.append({
                            **chosen_stop,
                            "gallons_purchased": round(gallons_needed, 2),
                            "cost": round(gallons_needed * chosen_stop["price_per_gallon"], 2),
                            "fill_type": "partial",
                        })

                    current_mile = chosen_stop["route_mile"]
                    remaining_range = (remaining_range - distance_to_chosen) + fill_range
                    continue

            distance_to_stop = chosen_stop["route_mile"] - current_mile
            remaining_at_stop = remaining_range - distance_to_stop
            gallons_to_fill = (self.vehicle_range - remaining_at_stop) / self.mpg

            if gallons_to_fill > 0:
                selected_stops.append({
                    **chosen_stop,
                    "gallons_purchased": round(gallons_to_fill, 2),
                    "cost": round(gallons_to_fill * chosen_stop["price_per_gallon"], 2),
                    "fill_type": "full",
                })

            current_mile = chosen_stop["route_mile"]
            remaining_range = self.vehicle_range

        total_gallons = total_distance_miles / self.mpg
        total_cost = sum(s["cost"] for s in selected_stops)

        clean_stops = []
        for s in selected_stops:
            clean_stops.append({
                "name": s["name"],
                "address": s["address"],
                "city": s["city"],
                "state": s["state"],
                "lat": s["lat"],
                "lng": s["lng"],
                "price_per_gallon": s["price_per_gallon"],
                "gallons_purchased": s["gallons_purchased"],
                "cost": s["cost"],
                "route_mile": round(s["route_mile"], 1),
            })

        return {
            "fuel_stops": clean_stops,
            "total_fuel_gallons": round(total_gallons, 2),
            "total_fuel_cost": round(total_cost, 2),
        }
