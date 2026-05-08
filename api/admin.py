from django.contrib import admin
from api.models import FuelStop


@admin.register(FuelStop)
class FuelStopAdmin(admin.ModelAdmin):
    list_display = ['opis_id', 'name', 'city', 'state', 'retail_price', 'latitude', 'longitude']
    list_filter = ['state']
    search_fields = ['name', 'city', 'state']
    list_per_page = 50
