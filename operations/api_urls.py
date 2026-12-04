from rest_framework.routers import DefaultRouter
from .api import (
    AssetViewSet,
    DepartmentViewSet,
    MaintenanceRequestViewSet,
    WorkOrderViewSet,
    SparePartViewSet,
)

# Register API endpoints
router = DefaultRouter()

router.register("assets", AssetViewSet)
router.register("departments", DepartmentViewSet)
router.register("maintenance-requests", MaintenanceRequestViewSet)
router.register("work-orders", WorkOrderViewSet)
router.register("spare-parts", SparePartViewSet)


# Define API URL patterns
urlpatterns = router.urls
