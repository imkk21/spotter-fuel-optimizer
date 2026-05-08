from rest_framework import serializers


class RouteRequestSerializer(serializers.Serializer):
    """
    Validation for route planning inputs.
    """
    start = serializers.CharField(max_length=255)
    finish = serializers.CharField(max_length=255)


class FuelStopSerializer(serializers.Serializer):
    """
    Output structure for selected fuel stops.
    """
    name = serializers.CharField()
    address = serializers.CharField()
    city = serializers.CharField()
    state = serializers.CharField()
    lat = serializers.FloatField()
    lng = serializers.FloatField()
    price_per_gallon = serializers.FloatField()
    gallons_purchased = serializers.FloatField()
    cost = serializers.FloatField()
    route_mile = serializers.FloatField()


class LocationSerializer(serializers.Serializer):
    """
    Geocoded location data.
    """
    name = serializers.CharField()
    lat = serializers.FloatField()
    lng = serializers.FloatField()


class RouteSummarySerializer(serializers.Serializer):
    """
    Overall trip statistics.
    """
    total_distance_miles = serializers.FloatField()
    total_fuel_gallons = serializers.FloatField()
    total_fuel_cost = serializers.FloatField()
    num_stops = serializers.IntegerField()
    mpg = serializers.IntegerField()
    vehicle_range_miles = serializers.IntegerField()


class RouteResponseSerializer(serializers.Serializer):
    """
    Final response wrapper for the routing endpoint.
    """
    route = serializers.DictField()
    fuel_stops = FuelStopSerializer(many=True)
    summary = RouteSummarySerializer()
