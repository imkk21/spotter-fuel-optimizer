import time
import logging

from django.conf import settings
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from api.serializers import RouteRequestSerializer
from api.services.routing import RoutingService
from api.services.optimizer import FuelOptimizer

logger = logging.getLogger(__name__)


@api_view(["POST"])
def plan_route(request):
    """
    Endpoint to plan an optimal fuel route.
    """
    serializer = RouteRequestSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    start_text = serializer.validated_data["start"]
    finish_text = serializer.validated_data["finish"]

    start_time = time.time()

    try:
        routing = RoutingService()
        route_data = routing.plan_route(start_text, finish_text)
        route_time = time.time() - start_time
        logger.info(f"Route fetched in {route_time:.2f}s")

    except ValueError as e:
        return Response(
            {"error": str(e)},
            status=status.HTTP_400_BAD_REQUEST,
        )
    except Exception as e:
        logger.exception("Routing error")
        return Response(
            {"error": f"Routing service error: {str(e)}"},
            status=status.HTTP_502_BAD_GATEWAY,
        )

    try:
        optimizer = FuelOptimizer()
        opt_start = time.time()
        optimization = optimizer.optimize(
            route_data["geometry"],
            route_data["distance_miles"],
        )
        opt_time = time.time() - opt_start
        logger.info(f"Optimization completed in {opt_time:.2f}s")

    except Exception as e:
        logger.exception("Optimization error")
        return Response(
            {"error": f"Optimization error: {str(e)}"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    total_time = time.time() - start_time

    response_data = {
        "route": {
            "start": route_data["start"],
            "finish": route_data["finish"],
            "distance_miles": round(route_data["distance_miles"], 1),
            "duration_hours": round(route_data["duration_seconds"] / 3600, 1),
            "geometry": route_data["geometry"],
        },
        "fuel_stops": optimization["fuel_stops"],
        "summary": {
            "total_distance_miles": round(route_data["distance_miles"], 1),
            "total_fuel_gallons": optimization["total_fuel_gallons"],
            "total_fuel_cost": optimization["total_fuel_cost"],
            "num_stops": len(optimization["fuel_stops"]),
            "mpg": settings.MPG,
            "vehicle_range_miles": settings.VEHICLE_RANGE_MILES,
        },
        "performance": {
            "total_time_seconds": round(total_time, 2),
            "routing_time_seconds": round(route_time, 2),
            "optimization_time_seconds": round(opt_time, 2),
            "api_calls_made": 3,
        },
    }

    return Response(response_data, status=status.HTTP_200_OK)


@api_view(["GET"])
def health_check(request):
    """
    Verifies system status and data availability.
    """
    from api.models import FuelStop
    stop_count = FuelStop.objects.filter(latitude__isnull=False).count()
    return Response({
        "status": "ok",
        "fuel_stops_loaded": stop_count,
        "ors_key_set": bool(settings.ORS_API_KEY),
    })
