import csv
from django.core.management.base import BaseCommand
from django.conf import settings
from api.models import FuelStop


class Command(BaseCommand):
    """
    Management command to import fuel data from a CSV file.
    """
    
    def add_arguments(self, parser):
        parser.add_argument(
            "--csv",
            type=str,
            default=str(settings.BASE_DIR / "fuel-prices-for-be-assessment.csv"),
        )

    def handle(self, *args, **options):
        csv_path = options["csv"]
        self.stdout.write(f"Importing data from: {csv_path}")

        # Reset database state
        FuelStop.objects.all().delete()

        stops = []
        unique_stations = {}

        with open(csv_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                try:
                    opis_id = int(row["OPIS Truckstop ID"])
                    price = float(row["Retail Price"])
                    
                    # Store only the lowest price for each station ID
                    if opis_id not in unique_stations or price < unique_stations[opis_id]["retail_price"]:
                        unique_stations[opis_id] = {
                            "opis_id": opis_id,
                            "name": row["Truckstop Name"].strip(),
                            "address": row["Address"].strip(),
                            "city": row["City"].strip(),
                            "state": row["State"].strip(),
                            "rack_id": int(row["Rack ID"]),
                            "retail_price": price,
                        }
                except (ValueError, KeyError):
                    continue

        for data in unique_stations.values():
            stops.append(FuelStop(**data))

        FuelStop.objects.bulk_create(stops, batch_size=500)

        self.stdout.write(
            self.style.SUCCESS(f"Loaded {len(stops)} unique fuel stations.")
        )
