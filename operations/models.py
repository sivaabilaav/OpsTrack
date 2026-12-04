from django.conf import settings
from django.db import models
from django.utils import timezone
from django.core.validators import MinValueValidator


# Department details
class Department(models.Model):

    name = models.CharField(max_length=100, unique=True)
    code = models.CharField(max_length=12, unique=True)
    description = models.TextField(blank=True)

    manager = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="managed_departments"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} ({self.code})"


# User role and profile details
class UserProfile(models.Model):

    ROLE_CHOICES = [
        ("ADMIN", "Admin"),
        ("MANAGER", "Manager"),
        ("EMPLOYEE", "Employee"),
        ("TECHNICIAN", "Technician"),
    ]

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile"
    )

    role = models.CharField(
        max_length=15,
        choices=ROLE_CHOICES,
        default="EMPLOYEE"
    )

    department = models.ForeignKey(
        Department,
        null=True,
        blank=True,
        on_delete=models.SET_NULL
    )

    phone = models.CharField(max_length=25, blank=True)

    skills = models.CharField(
        max_length=255,
        blank=True,
        help_text="Comma-separated skills for technicians"
    )

    def __str__(self):
        return f"{self.user.username} - {self.role}"


# Asset details
class Asset(models.Model):

    STATUS = [
        ("ACTIVE", "Active"),
        ("IN_REPAIR", "In repair"),
        ("RETIRED", "Retired"),
        ("DISPOSED", "Disposed"),
    ]

    CONDITION = [
        ("GOOD", "Good"),
        ("FAIR", "Fair"),
        ("POOR", "Poor"),
        ("CRITICAL", "Critical"),
    ]

    asset_tag = models.CharField(max_length=30, unique=True)
    name = models.CharField(max_length=140)
    category = models.CharField(max_length=80)
    serial_number = models.CharField(max_length=100, blank=True)

    department = models.ForeignKey(
        Department,
        on_delete=models.PROTECT,
        related_name="assets"
    )

    location = models.CharField(max_length=140)
    purchase_date = models.DateField(null=True, blank=True)

    purchase_cost = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0)]
    )

    warranty_until = models.DateField(null=True, blank=True)

    condition = models.CharField(
        max_length=12,
        choices=CONDITION,
        default="GOOD"
    )

    status = models.CharField(
        max_length=12,
        choices=STATUS,
        default="ACTIVE"
    )

    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.asset_tag} — {self.name}"


# Maintenance request details
class MaintenanceRequest(models.Model):

    PRIORITY = [
        ("LOW", "Low"),
        ("MEDIUM", "Medium"),
        ("HIGH", "High"),
        ("URGENT", "Urgent"),
    ]

    STATUS = [
        ("PENDING", "Pending"),
        ("APPROVED", "Approved"),
        ("REJECTED", "Rejected"),
        ("IN_PROGRESS", "In progress"),
        ("COMPLETED", "Completed"),
    ]

    asset = models.ForeignKey(
        Asset,
        on_delete=models.PROTECT,
        related_name="requests"
    )

    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="maintenance_requests"
    )

    title = models.CharField(max_length=160)
    description = models.TextField()

    priority = models.CharField(
        max_length=10,
        choices=PRIORITY,
        default="MEDIUM"
    )

    status = models.CharField(
        max_length=15,
        choices=STATUS,
        default="PENDING"
    )

    requested_at = models.DateTimeField(auto_now_add=True)

    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="reviewed_requests"
    )

    reviewed_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"MR-{self.pk or 'NEW'}: {self.title}"


# Work order details
class WorkOrder(models.Model):

    STATUS = [
        ("ASSIGNED", "Assigned"),
        ("IN_PROGRESS", "In progress"),
        ("ON_HOLD", "On hold"),
        ("COMPLETED", "Completed"),
        ("CANCELLED", "Cancelled"),
    ]

    request = models.OneToOneField(
        MaintenanceRequest,
        on_delete=models.PROTECT,
        related_name="work_order"
    )

    technician = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="work_orders"
    )

    assigned_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_work_orders"
    )

    title = models.CharField(max_length=160)
    instructions = models.TextField(blank=True)
    due_date = models.DateField(null=True, blank=True)

    status = models.CharField(
        max_length=15,
        choices=STATUS,
        default="ASSIGNED"
    )

    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    technician_notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"WO-{self.pk or 'NEW'}: {self.title}"


# Preventive maintenance schedule
class PreventiveSchedule(models.Model):

    FREQUENCY = [
        ("WEEKLY", "Weekly"),
        ("MONTHLY", "Monthly"),
        ("QUARTERLY", "Quarterly"),
        ("YEARLY", "Yearly"),
    ]

    asset = models.ForeignKey(
        Asset,
        on_delete=models.CASCADE,
        related_name="schedules"
    )

    title = models.CharField(max_length=150)

    frequency = models.CharField(
        max_length=12,
        choices=FREQUENCY
    )

    next_due = models.DateField()

    assigned_technician = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL
    )

    active = models.BooleanField(default=True)
    instructions = models.TextField(blank=True)

    def __str__(self):
        return f"{self.title} — {self.asset.asset_tag}"


# Preventive maintenance inspection history
class PreventiveMaintenanceRecord(models.Model):

    STATUS = [
        ("COMPLETED", "Completed — No Issue"),
        ("ISSUE_FOUND", "Issue Found"),
    ]

    schedule = models.ForeignKey(
        PreventiveSchedule,
        on_delete=models.PROTECT,
        related_name="inspection_records"
    )

    technician = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="preventive_inspections"
    )

    inspection_date = models.DateField(default=timezone.localdate)

    status = models.CharField(
        max_length=15,
        choices=STATUS,
        default="COMPLETED"
    )

    findings = models.TextField(
        help_text="Record the inspection observations and findings."
    )

    maintenance_request = models.ForeignKey(
        MaintenanceRequest,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="preventive_inspections"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return (
            f"Inspection - {self.schedule.title} "
            f"({self.inspection_date})"
        )

# Spare part inventory details
class SparePart(models.Model):

    sku = models.CharField(max_length=30, unique=True)
    name = models.CharField(max_length=120)
    description = models.TextField(blank=True)
    quantity = models.PositiveIntegerField(default=0)
    minimum_quantity = models.PositiveIntegerField(default=1)

    unit_cost = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0)]
    )

    location = models.CharField(max_length=100, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    @property
    def is_low_stock(self):
        return self.quantity <= self.minimum_quantity

    def __str__(self):
        return f"{self.sku} — {self.name}"


# Inventory transaction details
class InventoryTransaction(models.Model):

    TYPES = [
        ("STOCK_IN", "Stock in"),
        ("STOCK_OUT", "Stock out"),
        ("ADJUSTMENT", "Adjustment"),
    ]

    part = models.ForeignKey(
        SparePart,
        on_delete=models.PROTECT,
        related_name="transactions"
    )

    transaction_type = models.CharField(
        max_length=12,
        choices=TYPES
    )

    quantity = models.PositiveIntegerField()
    reference = models.CharField(max_length=100, blank=True)

    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT
    )

    created_at = models.DateTimeField(auto_now_add=True)


# Maintenance expense details
class MaintenanceExpense(models.Model):

    work_order = models.ForeignKey(
        WorkOrder,
        on_delete=models.CASCADE,
        related_name="expenses"
    )

    category = models.CharField(max_length=80)
    description = models.CharField(max_length=180, blank=True)

    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(0)]
    )

    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT
    )

    incurred_on = models.DateField(default=timezone.localdate)
    created_at = models.DateTimeField(auto_now_add=True)


# User notification details
class Notification(models.Model):

    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="opstrack_notifications"
    )

    title = models.CharField(max_length=150)
    message = models.CharField(max_length=255)
    url = models.CharField(max_length=255, blank=True)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
