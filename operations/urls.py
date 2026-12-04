from django.urls import path
from django.contrib.auth.views import LogoutView
from . import views

urlpatterns = [

    # User authentication
    path("login/", views.login_view, name="login"),
    path("signup/", views.signup_view, name="signup"),
    path("logout/", LogoutView.as_view(), name="logout"),

    # Dashboard
    path("", views.dashboard, name="dashboard"),

    # Preventive maintenance inspection
    path(
        "schedules/<int:pk>/inspect/",
        views.inspect_schedule,
        name="inspect_schedule"
    ),

    # Preventive inspection history
    path(
        "inspection-history/",
        views.inspection_history,
        name="inspection_history"
    ),

    # Maintenance request review
    path(
        "requests/<int:pk>/<str:decision>/",
        views.request_review,
        name="request_review"
    ),

    # Work order status update
    path(
        "work-orders/<int:pk>/<str:status>/",
        views.update_work_order,
        name="update_work_order"
    ),

    # Notifications
    path(
        "my/notifications/",
        views.notifications,
        name="notifications"
    ),

    path(
        "my/notifications/<int:pk>/read/",
        views.mark_notification_read,
        name="mark_notification_read"
    ),

    # Reports & Analytics
    path(
        "reports/overview/",
        views.reports,
        name="reports"
    ),

    # Asset Register CSV
    path(
        "reports/assets.csv",
        views.export_assets,
        name="export_assets"
    ),

    # Maintenance Requests CSV
    path(
        "reports/requests.csv",
        views.export_requests,
        name="export_requests"
    ),

    # Work Orders CSV
    path(
        "reports/work-orders.csv",
        views.export_work_orders,
        name="export_work_orders"
    ),

    # Maintenance Expenses CSV
    path(
        "reports/expenses.csv",
        views.export_expenses,
        name="export_expenses"
    ),

    # Inventory stock transactions
    path(
        "inventory/transaction/",
        views.inventory_transaction,
        name="inventory_transaction"
    ),

    # Inventory transaction history
    path(
        "inventory/history/",
        views.inventory_history,
        name="inventory_history"
    ),

    # List and create records (keep generic routes last)
    path(
        "<str:kind>/",
        views.listing,
        name="listing"
    ),

    path(
        "<str:kind>/add/",
        views.create_item,
        name="create_item"
    ),

]
