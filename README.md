# Fuel Route Optimizer API

A Django REST API that calculates the optimal (cheapest) fuel stops along a driving route in the USA, respecting a 500-mile vehicle range constraint.

## Features

- **Route Planning**: Enter start and finish US locations to get a driving route
- **Cost Optimization**: Greedy algorithm selects the cheapest fuel stops along your route
- **Range-Aware**: Respects 500-mile vehicle range with automatic multi-stop planning
- **Fast**: Pre-geocoded fuel stop database — only 3 external API calls per request
- **8,000+ Truck Stops**: Loaded from real OPIS fuel pricing data

## Tech Stack

- **Python 3.14** / **Django 5.2** / **Django REST Framework**
- **OpenRouteService** — Free routing & geocoding API (3 calls per request)
- **SQLite** — Pre-loaded fuel stop database with lat/lng coordinates
- **Greedy Optimization Algorithm** — Cost-minimizing fuel stop selection

## Quick Start

### 1. Setup Environment

```bash
python -m venv venv
source venv/bin/activate  # or venv\Scripts\activate on Windows
pip install -r requirements.txt
```

### 2. Set API Key

Get a free key from [OpenRouteService](https://openrouteservice.org/dev/#/signup):

```bash
# Windows PowerShell
$env:ORS_API_KEY = "your-api-key-here"

# Linux/Mac
export ORS_API_KEY=your-api-key-here
```

### 3. Initialize Database

```bash
python manage.py migrate
python manage.py load_fuel_data      # Import CSV → 6,738 unique stops
python manage.py geocode_stops       # Geocode city/state → lat/lng
```

### 4. Run Server

```bash
python manage.py runserver
```

## API Endpoints

### `POST /api/route/`

Plan an optimal fuel route.

**Request:**
```json
{
    "start": "New York, NY",
    "finish": "Los Angeles, CA"
}
```

**Response:**
```json
{
    "route": {
        "start": {"name": "New York, NY", "lat": 40.71, "lng": -74.00},
        "finish": {"name": "Los Angeles, CA", "lat": 34.05, "lng": -118.24},
        "distance_miles": 2791.2,
        "duration_hours": 40.5,
        "geometry": [[lng, lat], ...]
    },
    "fuel_stops": [
        {
            "name": "PILOT TRAVEL CENTER #31",
            "city": "Highland", "state": "IN",
            "lat": 41.55, "lng": -87.45,
            "price_per_gallon": 3.829,
            "gallons_purchased": 50.0,
            "cost": 191.45,
            "route_mile": 480
        }
    ],
    "summary": {
        "total_distance_miles": 2791.2,
        "total_fuel_gallons": 279.12,
        "total_fuel_cost": 912.45,
        "num_stops": 6,
        "mpg": 10,
        "vehicle_range_miles": 500
    },
    "performance": {
        "total_time_seconds": 1.85,
        "api_calls_made": 3
    }
}
```

### `GET /api/health/`

Health check — shows loaded stop count and API key status.

## Algorithm

The fuel stop optimizer uses a **greedy cost-minimizing strategy**:

1. Pre-filter fuel stops within a 25-mile corridor of the route (bounding box + precise distance)
2. Project each stop onto the route to determine its mile-marker position
3. At each position, look ahead within remaining fuel range:
   - If a **cheaper** stop exists ahead within range → fill just enough to reach it
   - If **no cheaper** stop exists → fill to full at the cheapest reachable stop
4. Continue until the destination is within range

**Constraints:**
- Vehicle range: 500 miles
- Fuel economy: 10 MPG
- Fuel tank capacity: 50 gallons

## Configuration

Constants in `fuel_router/settings.py`:

| Setting | Default | Description |
|---------|---------|-------------|
| `VEHICLE_RANGE_MILES` | 500 | Maximum miles per full tank |
| `MPG` | 10 | Miles per gallon |
| `ROUTE_CORRIDOR_MILES` | 25 | Search radius from route for stops |
