import time
from django.core.management.base import BaseCommand
from geopy.geocoders import Nominatim
from geopy.extra.rate_limiter import RateLimiter
from api.models import FuelStop


class Command(BaseCommand):
    """
    Geocodes truck stops based on city and state.
    """

    def add_arguments(self, parser):
        parser.add_argument(
            "--batch-size",
            type=int,
            default=100,
        )
        parser.add_argument(
            "--skip-existing",
            action="store_true",
            default=True,
        )

    def handle(self, *args, **options):
        batch_size = options["batch_size"]
        skip_existing = options["skip_existing"]

        geolocator = Nominatim(
            user_agent="spotter_nav_app",
            timeout=10,
        )
        geocode = RateLimiter(
            geolocator.geocode,
            min_delay_seconds=1.1,
            max_retries=3,
            error_wait_seconds=5,
        )

        if skip_existing:
            stops = FuelStop.objects.filter(latitude__isnull=True)
        else:
            stops = FuelStop.objects.all()

        location_map = {}
        for stop in stops:
            key = f"{stop.city.strip()}, {stop.state.strip()}"
            if key not in location_map:
                location_map[key] = []
            location_map[key].append(stop.id)

        total_locations = len(location_map)
        self.stdout.write(f"Processing {total_locations} unique locations.")

        if total_locations == 0:
            self.stdout.write(self.style.SUCCESS("All stations have coordinates."))
            return

        geocoded_count = 0
        failed_count = 0
        cache = {}

        for i, (location_text, stop_ids) in enumerate(location_map.items(), 1):
            try:
                if location_text in cache:
                    lat, lng = cache[location_text]
                else:
                    result = geocode(location_text + ", USA")
                    if result:
                        lat = result.latitude
                        lng = result.longitude
                        cache[location_text] = (lat, lng)
                    else:
                        parts = location_text.split(",")
                        if len(parts) == 2:
                            state_only = parts[1].strip() + ", USA"
                            result = geocode(state_only)
                            if result:
                                lat = result.latitude
                                lng = result.longitude
                                cache[location_text] = (lat, lng)
                            else:
                                failed_count += 1
                                continue
                        else:
                            failed_count += 1
                            continue

                FuelStop.objects.filter(id__in=stop_ids).update(
                    latitude=lat, longitude=lng
                )
                geocoded_count += 1

                if i % 50 == 0:
                    self.stdout.write(f"Progress: {i}/{total_locations}")

            except Exception as e:
                self.stderr.write(f"Error at {location_text}: {e}")
                failed_count += 1
                continue

        total_with_coords = FuelStop.objects.filter(latitude__isnull=False).count()
        self.stdout.write(
            self.style.SUCCESS(f"Complete. {total_with_coords} stations geocoded.")
        )
