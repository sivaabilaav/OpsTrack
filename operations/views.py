import csv
import calendar
from datetime import date, datetime, time, timedelta

from django.db.models.functions import TruncMonth
from django.urls import reverse
from django.contrib import messages
from django.contrib.auth import login, get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Count, Sum, Q, F
from django.http import HttpResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.views.decorators.http import require_POST

from .models import (
    Asset,
    Department,
    MaintenanceRequest,
    WorkOrder,
    PreventiveSchedule,
    PreventiveMaintenanceRecord,
    SparePart,
    InventoryTransaction,
    MaintenanceExpense,
    Notification,
    UserProfile,
)

from .forms import (
    AssetForm,
    DepartmentForm,
    MaintenanceRequestForm,
    WorkOrderForm,
    ScheduleForm,
    PreventiveInspectionForm,
    SparePartForm,
    InventoryTransactionForm,
    ExpenseForm,
)

from .decorators import roles_required

# --------------------------------------------------
# Notification helper
# --------------------------------------------------

def create_notification(recipient, title, message, url=""):

    if recipient:
        Notification.objects.create(
            recipient=recipient,
            title=title,
            message=message,
            url=url
        )

# --------------------------------------------------
# Preventive maintenance date calculation
# --------------------------------------------------

def calculate_next_due(inspection_date, frequency):

    if frequency == "WEEKLY":
        return inspection_date + timedelta(days=7)

    if frequency in ("MONTHLY", "QUARTERLY", "YEARLY"):

        months_to_add = {
            "MONTHLY": 1,
            "QUARTERLY": 3,
            "YEARLY": 12,
        }[frequency]

        month_index = (
            inspection_date.year * 12
            + inspection_date.month - 1
            + months_to_add
        )

        year = month_index // 12
        month = month_index % 12 + 1

        last_day = calendar.monthrange(year, month)[1]
        day = min(inspection_date.day, last_day)

        return date(year, month, day)

    raise ValueError(
        "Unsupported preventive maintenance frequency."
    )

# --------------------------------------------------
# User authentication
# --------------------------------------------------

def login_view(request):

    if request.user.is_authenticated:
        return redirect("dashboard")

    form = AuthenticationForm(
        request,
        data=request.POST or None
    )

    if request.method == "POST" and form.is_valid():

        login(request, form.get_user())
        return redirect("dashboard")

    return render(
        request,
        "operations/login.html",
        {"form": form}
    )


def signup_view(request):

    form = UserCreationForm(request.POST or None)

    if request.method == "POST" and form.is_valid():

        user = form.save()

        UserProfile.objects.get_or_create(
            user=user,
            defaults={"role": "EMPLOYEE"}
        )

        messages.success(
            request,
            "Account created. You can now sign in."
        )

        return redirect("login")

    return render(
        request,
        "operations/signup.html",
        {"form": form}
    )

# --------------------------------------------------
# Dashboard
# --------------------------------------------------

@login_required
def dashboard(request):

    today = timezone.localdate()

    context = {

        "asset_count": Asset.objects.count(),

        "active_assets": Asset.objects.filter(
            status="ACTIVE"
        ).count(),

        "open_requests": MaintenanceRequest.objects.exclude(
            status__in=["COMPLETED", "REJECTED"]
        ).count(),

        "open_orders": WorkOrder.objects.exclude(
            status__in=["COMPLETED", "CANCELLED"]
        ).count(),

        "completed_orders": WorkOrder.objects.filter(
            status="COMPLETED"
        ).count(),

        "low_stock": SparePart.objects.filter(
            quantity__lte=F("minimum_quantity")
        ).count(),

        "recent_requests": MaintenanceRequest.objects.select_related(
            "asset",
            "requested_by"
        ).order_by("-requested_at")[:6],

        "due_schedules": PreventiveSchedule.objects.filter(
            active=True,
            next_due__lte=today
        ).select_related(
            "asset"
        ).order_by(
            "next_due",
            "-pk"
        )[:5],

        "expense_total": MaintenanceExpense.objects.filter(
            incurred_on__year=today.year,
            incurred_on__month=today.month
        ).aggregate(
            total=Sum("amount")
        )["total"] or 0,

        "asset_states": Asset.objects.values(
            "condition"
        ).annotate(
            total=Count("id")
        ),
    }

    return render(
        request,
        "operations/dashboard.html",
        context
    )

# --------------------------------------------------
# List and search records
# --------------------------------------------------

@login_required
def listing(request, kind):

    config = {
        "assets": (
            Asset,
            "Assets",
            [
                "asset_tag",
                "name",
                "serial_number",
                "category",
                "department__name",
                "location",
                "condition",
                "status",
            ],
        ),

        "departments": (
            Department,
            "Departments",
            [
                "name",
                "code",
                "manager__username",
            ],
        ),

        "requests": (
            MaintenanceRequest,
            "Maintenance requests",
            [
                "title",
                "asset__asset_tag",
                "requested_by__username",
                "priority",
                "status",
            ],
        ),

        "work-orders": (
            WorkOrder,
            "Work orders",
            [
                "title",
                "request__asset__asset_tag",
                "technician__username",
                "status",
            ],
        ),

        "schedules": (
            PreventiveSchedule,
            "Preventive maintenance",
            [
                "title",
                "asset__asset_tag",
                "frequency",
                "next_due",
            ],
        ),

        "inventory": (
            SparePart,
            "Spare parts",
            [
                "sku",
                "name",
                "location",
            ],
        ),

        "expenses": (
            MaintenanceExpense,
            "Maintenance expenses",
            [
                "category",
                "description",
                "work_order__title",
                "amount",
                "incurred_on",
            ],
        ),
    }

    if kind not in config:
        return redirect("dashboard")

    model, title, fields = config[kind]

    qs = model.objects.all()

    # Employee access restriction
    if kind == "requests":

        profile = getattr(request.user, "profile", None)

        role = (
            profile.role
            if profile
            else (
                "ADMIN"
                if request.user.is_superuser
                else "EMPLOYEE"
            )
        )

        if role == "EMPLOYEE" and not request.user.is_superuser:
            qs = qs.filter(requested_by=request.user)

    # Technician work order restriction
    if kind == "work-orders":

        profile = getattr(request.user, "profile", None)

        role = (
            profile.role
            if profile
            else (
                "ADMIN"
                if request.user.is_superuser
                else "EMPLOYEE"
            )
        )

        if role == "TECHNICIAN" and not request.user.is_superuser:
            qs = qs.filter(technician=request.user)

    # Technician preventive schedule restriction
    if kind == "schedules":

        profile = getattr(request.user, "profile", None)

        role = (
            profile.role
            if profile
            else (
                "ADMIN"
                if request.user.is_superuser
                else "EMPLOYEE"
            )
        )

        if role == "TECHNICIAN" and not request.user.is_superuser:
            qs = qs.filter(assigned_technician=request.user)

    # Search
    search = request.GET.get("q", "").strip()

    if search:

        query = Q()

        for field in fields:
            query |= Q(**{field + "__icontains": search})

        qs = qs.filter(query)

    # Consistent sorting: newest records first
    ordering = {
        "assets": ("-created_at", "-pk"),
        "departments": ("-created_at", "-pk"),
        "requests": ("-requested_at", "-pk"),
        "work-orders": ("-created_at", "-pk"),
        "schedules": ("-pk",),
        "inventory": ("-updated_at", "-pk"),
        "expenses": ("-created_at", "-pk"),
    }

    qs = qs.order_by(*ordering[kind])

    if kind not in ("departments", "inventory"):
        qs = qs.select_related()

    return render(
        request,
        "operations/listing.html",
        {
            "items": qs[:250],
            "title": title,
            "kind": kind,
            "search": search,
        }
    )


# --------------------------------------------------
# Create new records
# --------------------------------------------------

@login_required
def create_item(request, kind):

    profile = getattr(request.user, "profile", None)

    role = (
        profile.role
        if profile
        else (
            "ADMIN"
            if request.user.is_superuser
            else "EMPLOYEE"
        )
    )
        # Only administrators can create assets and departments.
    if kind in ("assets", "departments"):

        if role != "ADMIN" and not request.user.is_superuser:
            raise PermissionDenied
    # Employees and technicians can submit maintenance requests.
    if kind == "requests":

     if role not in ("EMPLOYEE", "TECHNICIAN") and not request.user.is_superuser:
        raise PermissionDenied

    # Only administrators can create work orders.
    if kind == "work-orders":

        if role != "ADMIN" and not request.user.is_superuser:
            raise PermissionDenied

    # Only administrators can create preventive schedules.
    if kind == "schedules":

        if role != "ADMIN" and not request.user.is_superuser:
            raise PermissionDenied

    # Only administrators can manage spare parts.
    if kind == "inventory":

        if role != "ADMIN" and not request.user.is_superuser:
            raise PermissionDenied

    # Only administrators can record maintenance expenses.
    if kind == "expenses":

        if role != "ADMIN" and not request.user.is_superuser:
            raise PermissionDenied

    configs = {

        "assets": (
            AssetForm,
            "Add asset"
        ),

        "departments": (
            DepartmentForm,
            "Add department"
        ),

        "requests": (
            MaintenanceRequestForm,
            "Submit maintenance request"
        ),

        "work-orders": (
            WorkOrderForm,
            "Create work order"
        ),

        "schedules": (
            ScheduleForm,
            "Schedule maintenance"
        ),

        "inventory": (
            SparePartForm,
            "Add spare part"
        ),

        "expenses": (
            ExpenseForm,
            "Record expense"
        ),
    }

    if kind not in configs:
        return redirect("dashboard")

    form_class, title = configs[kind]

    form = form_class(
        request.POST or None
    )

    if request.method == "POST" and form.is_valid():

        obj = form.save(commit=False)

        if kind == "requests":
            obj.requested_by = request.user

        if kind == "work-orders":
            obj.assigned_by = request.user

        if kind == "expenses":
            obj.recorded_by = request.user

        obj.save()

        # Notify administrators about new maintenance requests.
        if kind == "requests":

            admin_profiles = UserProfile.objects.filter(
                role="ADMIN"
            ).select_related("user")

            admin_users = [
                profile.user
                for profile in admin_profiles
                if profile.user_id != request.user.pk
            ]

            User = get_user_model()

            additional_admins = User.objects.filter(
                Q(is_superuser=True) | Q(is_staff=True)
            ).exclude(
                pk=request.user.pk
            )

            recipients = {
                user.pk: user
                for user in admin_users + list(additional_admins)
            }

            for admin in recipients.values():

                create_notification(
                    recipient=admin,
                    title="New maintenance request submitted",
                    message=(
                        f"New request MR-{obj.pk}: "
                        f"{obj.title} was submitted by "
                        f"{request.user.username}."
                    )
                )

        # Notify the assigned technician about a new work order.
        if kind == "work-orders":

            create_notification(
                recipient=obj.technician,
                title="New work order assigned",
                message=(
                    f"Work order WO-{obj.pk}: "
                    f"{obj.title} has been assigned to you."
                )
            )

        # Notify the assigned technician about a new schedule.
        if kind == "schedules" and obj.assigned_technician:

            create_notification(
                recipient=obj.assigned_technician,
                title="Preventive maintenance assigned",
                message=(
                    f"Preventive schedule '{obj.title}' has been "
                    f"assigned to you for asset "
                    f"{obj.asset.asset_tag}."
                ),
                url="/schedules/"
            )

        messages.success(
            request,
            f"{title} successfully."
        )

        return redirect(
            "listing",
            kind=kind
        )

    return render(
        request,
        "operations/form.html",
        {
            "form": form,
            "title": title,
            "kind": kind,
        }
    )

# --------------------------------------------------
# Inventory stock transaction
# ADMIN ONLY
# STOCK IN / STOCK OUT / ADJUSTMENT
# --------------------------------------------------

@login_required
@roles_required("ADMIN")
def inventory_transaction(request):

    form = InventoryTransactionForm(
        request.POST or None
    )

    if request.method == "POST" and form.is_valid():

        part_id = form.cleaned_data["part"].pk
        transaction_type = form.cleaned_data["transaction_type"]
        quantity = form.cleaned_data["quantity"]
        reference = form.cleaned_data["reference"]

        try:

            with transaction.atomic():

                part = get_object_or_404(
                    SparePart.objects.select_for_update(),
                    pk=part_id
                )

                previous_quantity = part.quantity
                minimum_quantity = part.minimum_quantity

                if transaction_type == "STOCK_IN":

                    new_quantity = previous_quantity + quantity

                elif transaction_type == "STOCK_OUT":

                    if quantity > previous_quantity:

                        raise ValueError(
                            f"Insufficient stock. "
                            f"Available quantity: {previous_quantity}."
                        )

                    new_quantity = previous_quantity - quantity

                elif transaction_type == "ADJUSTMENT":

                    new_quantity = quantity

                else:

                    raise ValueError(
                        "Invalid inventory transaction type."
                    )

                part.quantity = new_quantity

                part.save(
                    update_fields=["quantity", "updated_at"]
                )

                InventoryTransaction.objects.create(
                    part=part,
                    transaction_type=transaction_type,
                    quantity=quantity,
                    reference=reference,
                    recorded_by=request.user,
                )

                crossed_low_stock = (
                    previous_quantity > minimum_quantity
                    and new_quantity <= minimum_quantity
                )

                if crossed_low_stock:

                    admin_profiles = UserProfile.objects.filter(
                        role="ADMIN"
                    ).select_related("user")

                    admin_users = [
                        profile.user
                        for profile in admin_profiles
                    ]

                    User = get_user_model()

                    additional_admins = User.objects.filter(
                        Q(is_superuser=True) | Q(is_staff=True)
                    )

                    recipients = {
                        user.pk: user
                        for user in (
                            admin_users + list(additional_admins)
                        )
                    }

                    for admin in recipients.values():

                        create_notification(
                            recipient=admin,
                            title="Low stock alert",
                            message=(
                                f"{part.name} (SKU: {part.sku}) "
                                f"has reached low stock. "
                                f"Available quantity: {new_quantity}. "
                                f"Minimum quantity: {minimum_quantity}."
                            ),
                            url=reverse(
                                "listing",
                                kwargs={"kind": "inventory"}
                            )
                        )

        except ValueError as error:

            form.add_error(
                "quantity",
                str(error)
            )

        else:

            messages.success(
                request,
                (
                    f"{part.name} stock updated successfully. "
                    f"Previous: {previous_quantity}, "
                    f"Current: {new_quantity}."
                )
            )

            return redirect(
                "listing",
                kind="inventory"
            )

    return render(
        request,
        "operations/form.html",
        {
            "form": form,
            "title": "Record Stock Transaction",
            "kind": "inventory",
        }
    )

# --------------------------------------------------
# Inventory transaction history
# ADMIN ONLY
# --------------------------------------------------

@login_required
@roles_required("ADMIN")
def inventory_history(request):

    qs = InventoryTransaction.objects.select_related(
        "part",
        "recorded_by"
    ).order_by(
        "-created_at"
    )

    search = request.GET.get("q", "").strip()

    if search:

        query = (
            Q(part__sku__icontains=search)
            | Q(part__name__icontains=search)
            | Q(reference__icontains=search)
            | Q(recorded_by__username__icontains=search)
            | Q(transaction_type__icontains=search)
        )

        qs = qs.filter(query)

    return render(
        request,
        "operations/inventory_history.html",
        {
            "items": qs[:250],
            "title": "Inventory Transaction History",
            "search": search,
        }
    )

# --------------------------------------------------
# Submit preventive maintenance inspection
# ASSIGNED TECHNICIAN ONLY
# --------------------------------------------------

@login_required
@roles_required("TECHNICIAN")
def inspect_schedule(request, pk):

    schedule = get_object_or_404(
        PreventiveSchedule,
        pk=pk,
        assigned_technician=request.user,
        active=True
    )

    form = PreventiveInspectionForm(
        request.POST or None,
        initial={
            "inspection_date": timezone.localdate()
        }
    )

    if request.method == "POST" and form.is_valid():

        inspection_date = form.cleaned_data["inspection_date"]
        inspection_status = form.cleaned_data["status"]
        findings = form.cleaned_data["findings"]

        with transaction.atomic():

            record = form.save(commit=False)
            record.schedule = schedule
            record.technician = request.user

            maintenance_request = None

            if inspection_status == "ISSUE_FOUND":

                maintenance_request = MaintenanceRequest.objects.create(
                    asset=schedule.asset,
                    requested_by=request.user,
                    title=(
                        "Issue found during preventive inspection: "
                        f"{schedule.title}"
                    ),
                    description=(
                        f"Preventive schedule: {schedule.title}\n"
                        f"Asset: {schedule.asset.asset_tag}\n"
                        f"Inspection date: {inspection_date}\n\n"
                        f"Inspection findings:\n{findings}"
                    ),
                    priority="MEDIUM",
                )

                record.maintenance_request = maintenance_request

            record.save()

            schedule.next_due = calculate_next_due(
                inspection_date,
                schedule.frequency
            )

            schedule.save(
                update_fields=["next_due"]
            )

            if inspection_status == "ISSUE_FOUND":

                admin_profiles = UserProfile.objects.filter(
                    role="ADMIN"
                ).select_related("user")

                admin_users = [
                    profile.user
                    for profile in admin_profiles
                    if profile.user_id != request.user.pk
                ]

                User = get_user_model()

                additional_admins = User.objects.filter(
                    Q(is_superuser=True) | Q(is_staff=True)
                ).exclude(
                    pk=request.user.pk
                )

                recipients = {
                    user.pk: user
                    for user in admin_users + list(additional_admins)
                }

                for admin in recipients.values():

                    create_notification(
                        recipient=admin,
                        title="Issue found during preventive inspection",
                        message=(
                            f"Inspection of {schedule.asset.asset_tag} "
                            f"found an issue. Maintenance request "
                            f"MR-{maintenance_request.pk} "
                            f"is awaiting review."
                        ),
                        url="/requests/"
                    )

        if inspection_status == "ISSUE_FOUND":

            messages.warning(
                request,
                (
                    "Inspection saved. A pending maintenance request "
                    "has been created for administrator review."
                )
            )

        else:

            messages.success(
                request,
                (
                    "Inspection completed successfully. "
                    f"Next inspection is due on {schedule.next_due}."
                )
            )

        return redirect(
            "listing",
            kind="schedules"
        )

    return render(
        request,
        "operations/form.html",
        {
            "form": form,
            "title": "Submit Preventive Inspection",
            "kind": "schedules",
        }
    )

# --------------------------------------------------
# Review maintenance requests
# ADMIN ONLY
# --------------------------------------------------

@login_required
@roles_required("ADMIN")
def request_review(request, pk, decision):

    if request.method != "POST":

        return redirect(
            "listing",
            kind="requests"
        )

    item = get_object_or_404(
        MaintenanceRequest,
        pk=pk
    )

    if decision not in ("approve", "reject"):

        return redirect(
            "listing",
            kind="requests"
        )

    new_status = (
        "APPROVED"
        if decision == "approve"
        else "REJECTED"
    )

    if item.status != new_status:

        item.status = new_status
        item.reviewed_by = request.user
        item.reviewed_at = timezone.now()
        item.save()

        decision_label = (
            "approved"
            if decision == "approve"
            else "rejected"
        )

        create_notification(
            recipient=item.requested_by,
            title=f"Maintenance request {decision_label}",
            message=(
                f"Your request MR-{item.pk}: "
                f"{item.title} has been {decision_label}."
            )
        )

    messages.success(
        request,
        f"Request {decision}d."
    )

    return redirect(
        "listing",
        kind="requests"
    )

# --------------------------------------------------
# Update work order status
# ASSIGNED TECHNICIAN ONLY
# --------------------------------------------------

@login_required
@roles_required("TECHNICIAN")
def update_work_order(request, pk, status):

    if request.method != "POST":

        return redirect(
            "listing",
            kind="work-orders"
        )

    item = get_object_or_404(
        WorkOrder,
        pk=pk,
        technician=request.user
    )

    allowed = {
        "start": "IN_PROGRESS",
        "hold": "ON_HOLD",
        "complete": "COMPLETED",
    }

    if status not in allowed:

        return redirect(
            "listing",
            kind="work-orders"
        )

    new_status = allowed[status]

    valid_transitions = {
        "start": ["ASSIGNED", "ON_HOLD"],
        "hold": ["IN_PROGRESS"],
        "complete": ["IN_PROGRESS"],
    }

    if item.status not in valid_transitions[status]:

        messages.warning(
            request,
            "This work order cannot be updated from its current status."
        )

        return redirect(
            "listing",
            kind="work-orders"
        )

    item.status = new_status

    if status == "start":
        item.started_at = timezone.now()

    if status == "complete":
        item.completed_at = timezone.now()

    item.save()

    if status == "complete":

        item.request.status = "COMPLETED"
        item.request.save(
            update_fields=["status"]
        )

        item.request.asset.status = "ACTIVE"
        item.request.asset.save(
            update_fields=["status"]
        )

    notification_messages = {

        "start": (
            "Maintenance work started",
            (
                f"Work on your request "
                f"MR-{item.request.pk} has started."
            )
        ),

        "hold": (
            "Maintenance work on hold",
            (
                f"Work on your request "
                f"MR-{item.request.pk} has been put on hold."
            )
        ),

        "complete": (
            "Maintenance work completed",
            (
                f"Your request MR-{item.request.pk}: "
                f"{item.title} has been completed."
            )
        ),
    }

    notification_title, notification_message = (
        notification_messages[status]
    )

    create_notification(
        recipient=item.request.requested_by,
        title=notification_title,
        message=notification_message
    )

    messages.success(
        request,
        "Work order updated."
    )

    return redirect(
        "listing",
        kind="work-orders"
    )

# --------------------------------------------------
# Display user notifications
# --------------------------------------------------

@login_required
def notifications(request):

    items = Notification.objects.filter(
        recipient=request.user
    )

    return render(
        request,
        "operations/notifications.html",
        {
            "items": items
        }
    )

# --------------------------------------------------
# Mark notification as read
# --------------------------------------------------

@login_required
@require_POST
def mark_notification_read(request, pk):

    item = get_object_or_404(
        Notification,
        pk=pk,
        recipient=request.user
    )

    item.is_read = True

    item.save(
        update_fields=["is_read"]
    )

    return redirect("notifications")

# --------------------------------------------------
# Reports & Analytics WITH CHART DATA
# --------------------------------------------------

@login_required
def reports(request):

    today = timezone.localdate()

    from_date = request.GET.get("from_date", "").strip()
    to_date = request.GET.get("to_date", "").strip()

    date_error = ""

    # Default date range: current month
    if not from_date and not to_date:

        from_date = today.replace(day=1).isoformat()
        to_date = today.isoformat()

    request_qs = MaintenanceRequest.objects.all()
    order_qs = WorkOrder.objects.all()
    expense_qs = MaintenanceExpense.objects.all()

    start_date = None
    end_date = None

    # Validate From Date
    if from_date:

        try:
            start_date = date.fromisoformat(from_date)

        except ValueError:
            date_error = "Please enter a valid From Date."

    # Validate To Date
    if to_date:

        try:
            end_date = date.fromisoformat(to_date)

        except ValueError:
            date_error = "Please enter a valid To Date."

    # Validate date range
    if start_date and end_date and start_date > end_date:

        date_error = "From Date cannot be later than To Date."

    # Apply date filters
    if date_error:

        request_qs = request_qs.none()
        order_qs = order_qs.none()
        expense_qs = expense_qs.none()

    else:

        current_tz = timezone.get_current_timezone()

        if start_date:

            start_datetime = timezone.make_aware(
                datetime.combine(start_date, time.min),
                current_tz
            )

            request_qs = request_qs.filter(
                requested_at__gte=start_datetime
            )

            order_qs = order_qs.filter(
                created_at__gte=start_datetime
            )

            expense_qs = expense_qs.filter(
                incurred_on__gte=start_date
            )

        if end_date:

            end_exclusive = end_date + timedelta(days=1)

            end_datetime = timezone.make_aware(
                datetime.combine(end_exclusive, time.min),
                current_tz
            )

            request_qs = request_qs.filter(
                requested_at__lt=end_datetime
            )

            order_qs = order_qs.filter(
                created_at__lt=end_datetime
            )

            expense_qs = expense_qs.filter(
                incurred_on__lte=end_date
            )

    # Asset Reports
    asset_by_department = (
        Department.objects.annotate(
            total_assets=Count("assets")
        ).order_by("name")
    )

    asset_by_status = (
        Asset.objects.values("status")
        .annotate(total=Count("id"))
        .order_by("status")
    )

    # Maintenance Reports
    request_by_status = (
        request_qs.values("status")
        .annotate(total=Count("id"))
        .order_by("status")
    )

    order_by_status = (
        order_qs.values("status")
        .annotate(total=Count("id"))
        .order_by("status")
    )

    # Expense Reports - Category Wise
    expense_by_category = (
        expense_qs.values("category")
        .annotate(
            total_amount=Sum("amount"),
            total_records=Count("id")
        )
        .order_by("-total_amount")
    )

    # Expense Reports - Monthly
    monthly_expenses = (
        expense_qs.annotate(
            month=TruncMonth("incurred_on")
        )
        .values("month")
        .annotate(
            total_amount=Sum("amount")
        )
        .order_by("month")
    )

    # --------------------------------------------------
    # Chart 1: Maintenance Requests by Status
    # Donut chart
    # --------------------------------------------------

    request_chart_labels = [
        item["status"].replace("_", " ").title()
        for item in request_by_status
    ]

    request_chart_data = [
        item["total"]
        for item in request_by_status
    ]

    # --------------------------------------------------
    # Chart 2: Assets by Department
    # Bar chart
    # --------------------------------------------------

    department_chart_labels = [
        item.name
        for item in asset_by_department
    ]

    department_chart_data = [
        item.total_assets
        for item in asset_by_department
    ]

    # --------------------------------------------------
    # Chart 3: Monthly Maintenance Expenses
    # Line chart
    # --------------------------------------------------

    expense_chart_labels = [
        item["month"].strftime("%b %Y")
        for item in monthly_expenses
    ]

    expense_chart_data = [
        float(item["total_amount"] or 0)
        for item in monthly_expenses
    ]

    # Operational Overview
    context = {

        "assets": Asset.objects.count(),

        "requests": request_qs.count(),

        "orders": order_qs.count(),

        "expenses": expense_qs.aggregate(
            total=Sum("amount")
        )["total"] or 0,

        "from_date": from_date,

        "to_date": to_date,

        "date_error": date_error,

        "asset_by_department": asset_by_department,

        "asset_by_status": asset_by_status,

        "request_by_status": request_by_status,

        "order_by_status": order_by_status,

        "expense_by_category": expense_by_category,

        "monthly_expenses": monthly_expenses,

        # Chart data
        "request_chart_labels": request_chart_labels,
        "request_chart_data": request_chart_data,

        "department_chart_labels": department_chart_labels,
        "department_chart_data": department_chart_data,

        "expense_chart_labels": expense_chart_labels,
        "expense_chart_data": expense_chart_data,
    }

    return render(
        request,
        "operations/reports.html",
        context
    )


# --------------------------------------------------
# Export asset records as CSV
# --------------------------------------------------

@login_required
def export_assets(request):

    response = HttpResponse(
        content_type="text/csv"
    )

    response["Content-Disposition"] = (
        'attachment; filename="opstrack-assets.csv"'
    )

    writer = csv.writer(response)

    writer.writerow([
        "Asset tag",
        "Name",
        "Category",
        "Department",
        "Location",
        "Condition",
        "Status",
        "Purchase cost",
    ])

    for asset in Asset.objects.select_related(
        "department"
    ).all():

        writer.writerow([
            asset.asset_tag,
            asset.name,
            asset.category,
            asset.department.name,
            asset.location,
            asset.condition,
            asset.status,
            asset.purchase_cost,
        ])

    return response


# --------------------------------------------------
# Export maintenance requests as CSV
# ADMIN ONLY
# --------------------------------------------------

@login_required
@roles_required("ADMIN")
def export_requests(request):

    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = (
        'attachment; filename="opstrack-maintenance-requests.csv"'
    )

    writer = csv.writer(response)

    writer.writerow([
        "Request ID",
        "Asset Tag",
        "Asset Name",
        "Title",
        "Description",
        "Priority",
        "Status",
        "Requested By",
        "Requested At",
    ])

    items = MaintenanceRequest.objects.select_related(
        "asset",
        "requested_by",
    ).order_by("id")

    for item in items:
        writer.writerow([
            item.pk,
            item.asset.asset_tag,
            item.asset.name,
            item.title,
            item.description,
            item.priority,
            item.status,
            item.requested_by.username,
            item.requested_at,
        ])

    return response

# --------------------------------------------------
# Export work orders as CSV
# ADMIN ONLY
# --------------------------------------------------

@login_required
@roles_required("ADMIN")
def export_work_orders(request):

    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = (
        'attachment; filename="opstrack-work-orders.csv"'
    )

    writer = csv.writer(response)

    writer.writerow([
        "Work Order ID",
        "Request ID",
        "Asset Tag",
        "Asset Name",
        "Title",
        "Technician",
        "Assigned By",
        "Status",
        "Created At",
        "Started At",
        "Completed At",
    ])

    items = WorkOrder.objects.select_related(
        "request",
        "request__asset",
        "technician",
        "assigned_by",
    ).order_by("id")

    for item in items:
        writer.writerow([
            item.pk,
            item.request_id,
            item.request.asset.asset_tag,
            item.request.asset.name,
            item.title,
            getattr(item.technician, "username", ""),
            getattr(item.assigned_by, "username", ""),
            item.status,
            item.created_at,
            item.started_at,
            item.completed_at,
        ])

    return response


# --------------------------------------------------
# Export maintenance expenses as CSV
# ADMIN ONLY
# --------------------------------------------------

@login_required
@roles_required("ADMIN")
def export_expenses(request):

    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = (
        'attachment; filename="opstrack-maintenance-expenses.csv"'
    )

    writer = csv.writer(response)

    writer.writerow([
        "Expense ID",
        "Work Order ID",
        "Work Order Title",
        "Category",
        "Description",
        "Amount",
        "Recorded By",
        "Incurred On",
        "Created At",
    ])

    items = MaintenanceExpense.objects.select_related(
        "work_order",
        "recorded_by",
    ).order_by("id")

    for item in items:
        writer.writerow([
            item.pk,
            item.work_order_id,
            item.work_order.title,
            item.category,
            item.description,
            item.amount,
            getattr(item.recorded_by, "username", ""),
            item.incurred_on,
            item.created_at,
        ])

    return response


# --------------------------------------------------
# Preventive inspection history
# ADMIN: ALL RECORDS
# TECHNICIAN: OWN RECORDS ONLY
# --------------------------------------------------

@login_required
@roles_required("ADMIN", "TECHNICIAN")
def inspection_history(request):

    profile = getattr(request.user, "profile", None)

    role = (
        profile.role
        if profile
        else (
            "ADMIN"
            if request.user.is_superuser
            else "EMPLOYEE"
        )
    )

    if role == "ADMIN" or request.user.is_superuser:

        qs = PreventiveMaintenanceRecord.objects.all()

    elif role == "TECHNICIAN":

        qs = PreventiveMaintenanceRecord.objects.filter(
            technician=request.user
        )

    else:
        raise PermissionDenied

    qs = qs.select_related(
        "schedule",
        "schedule__asset",
        "technician",
        "maintenance_request",
    ).order_by(
        "-inspection_date",
        "-created_at"
    )

    search = request.GET.get("q", "").strip()

    if search:

        query = (
            Q(schedule__title__icontains=search)
            | Q(schedule__asset__asset_tag__icontains=search)
            | Q(schedule__asset__name__icontains=search)
            | Q(technician__username__icontains=search)
            | Q(findings__icontains=search)
            | Q(status__icontains=search)
        )

        qs = qs.filter(query)

    return render(
        request,
        "operations/inspection_history.html",
        {
            "items": qs[:250],
            "title": "Preventive Inspection History",
            "search": search,
            "user_role": role,
        }
    )
