from rest_framework import serializers, viewsets, permissions
from .models import (
    Asset,
    Department,
    MaintenanceRequest,
    WorkOrder,
    SparePart,
)


# Asset serializer
class AssetSerializer(serializers.ModelSerializer):

    department_name = serializers.CharField(
        source="department.name",
        read_only=True
    )

    class Meta:
        model = Asset
        fields = "__all__"


# Department serializer
class DepartmentSerializer(serializers.ModelSerializer):

    class Meta:
        model = Department
        fields = "__all__"


# Maintenance request serializer
class MaintenanceRequestSerializer(serializers.ModelSerializer):

    class Meta:
        model = MaintenanceRequest
        fields = "__all__"

        read_only_fields = [
            "requested_by",
            "status",
            "reviewed_by",
            "reviewed_at",
        ]


# Work order serializer
class WorkOrderSerializer(serializers.ModelSerializer):

    class Meta:
        model = WorkOrder
        fields = "__all__"


# Spare part serializer
class SparePartSerializer(serializers.ModelSerializer):

    class Meta:
        model = SparePart
        fields = "__all__"


# Asset API viewset
class AssetViewSet(viewsets.ModelViewSet):

    queryset = Asset.objects.select_related("department").all()
    serializer_class = AssetSerializer
    permission_classes = [permissions.IsAuthenticated]


# Department API viewset
class DepartmentViewSet(viewsets.ModelViewSet):

    queryset = Department.objects.all()
    serializer_class = DepartmentSerializer
    permission_classes = [permissions.IsAuthenticated]


# Maintenance request API viewset
class MaintenanceRequestViewSet(viewsets.ModelViewSet):

    queryset = MaintenanceRequest.objects.select_related(
        "asset",
        "requested_by"
    ).all()

    serializer_class = MaintenanceRequestSerializer
    permission_classes = [permissions.IsAuthenticated]

    # Set the logged-in user as the requester
    def perform_create(self, serializer):
        serializer.save(requested_by=self.request.user)


# Work order API viewset
class WorkOrderViewSet(viewsets.ModelViewSet):

    queryset = WorkOrder.objects.select_related(
        "request",
        "technician"
    ).all()

    serializer_class = WorkOrderSerializer
    permission_classes = [permissions.IsAuthenticated]


# Spare part API viewset
class SparePartViewSet(viewsets.ModelViewSet):

    queryset = SparePart.objects.all()
    serializer_class = SparePartSerializer
    permission_classes = [permissions.IsAuthenticated]
