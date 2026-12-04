from django.contrib import admin
from .models import (
    Department,
    UserProfile,
    Asset,
    MaintenanceRequest,
    WorkOrder,
    PreventiveSchedule,
    PreventiveMaintenanceRecord,
    SparePart,
    InventoryTransaction,
    MaintenanceExpense,
    Notification,
)


@admin.register(PreventiveMaintenanceRecord)
class PreventiveMaintenanceRecordAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "schedule",
        "technician",
        "inspection_date",
        "status",
        "maintenance_request",
    )

    list_filter = (
        "status",
        "inspection_date",
    )

    search_fields = (
        "schedule__title",
        "technician__username",
        "findings",
    )


admin.site.register([
    Department,
    UserProfile,
    Asset,
    MaintenanceRequest,
    WorkOrder,
    PreventiveSchedule,
    SparePart,
    InventoryTransaction,
    MaintenanceExpense,
    Notification,
])
