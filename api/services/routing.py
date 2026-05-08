import requests
import logging
from django.conf import settings

logger = logging.getLogger(__name__)


class RoutingService:
    """
    Handles API interactions with OpenRouteService for mapping and navigation.
    """

    BASE_URL = "https://api.openrouteservice.org"

    def __init__(self):
        self.api_key = settings.ORS_API_KEY
        if not self.api_key:
            raise ValueError("ORS_API_KEY is not configured in settings.")
            
        self.headers = {
            "Authorization": self.api_key,
            "Content-Type": "application/json",
        }

    def geocode(self, location_text):
        """
        Converts an address or location name into coordinates.
        """
        url = f"{self.BASE_URL}/geocode/search"
        params = {
            "api_key": self.api_key,
            "text": location_text,
            "boundary.country": "US",
            "size": 1,
        }

        resp = requests.get(url, params=params, timeout=10)
        resp.raise_for_status()
        data = resp.json()

        features = data.get("features", [])
        if not features:
            raise ValueError(f"Location not found: '{location_text}'")

        coords = features[0]["geometry"]["coordinates"]
        label = features[0]["properties"].get("label", location_text)

        return {
            "lat": coords[1],
            "lng": coords[0],
            "name": label,
        }

    def get_route(self, start_coords, end_coords):
        """
        Fetches the driving path between two sets of coordinates.
        """
        import openrouteservice
        
        client = openrouteservice.Client(key=self.api_key)
        
        coords = [
            (start_coords[1], start_coords[0]),
            (end_coords[1], end_coords[0]),
        ]
        
        try:
            routes = client.directions(
                coordinates=coords,
                profile='driving-car',
                format='geojson',
                validate=False,
                radiuses=[5000, 5000],
            )
            
            route = routes['features'][0]
            summary = route['properties']['summary']
            geometry = route['geometry']['coordinates']
            
            return {
                "distance_miles": summary["distance"] / 1609.34,
                "duration_seconds": summary["duration"],
                "geometry": geometry,
            }
        except Exception as e:
            logger.error(f"Routing Error: {e}")
            raise

    def plan_route(self, start_text, finish_text):
        """
        Coordinates geocoding and route retrieval for a complete trip plan.
        """
        start = self.geocode(start_text)
        finish = self.geocode(finish_text)

        route = self.get_route(
            (start["lat"], start["lng"]),
            (finish["lat"], finish["lng"]),
        )

        return {
            "start": start,
            "finish": finish,
            "distance_miles": route["distance_miles"],
            "duration_seconds": route["duration_seconds"],
            "geometry": route["geometry"],
        }
