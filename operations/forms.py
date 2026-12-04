from django import forms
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
    UserProfile,
)

# --------------------------------------------------
# Common form styling
# --------------------------------------------------

class StyledModelForm(forms.ModelForm):

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        for field_name, field in self.fields.items():

            if isinstance(field.widget, forms.CheckboxInput):
                field.widget.attrs.update({
                    "class": "form-check-input"
                })

            else:
                field.widget.attrs.update({
                    "class": "form-control"
                })

# --------------------------------------------------
# Asset form
# --------------------------------------------------

class AssetForm(StyledModelForm):

    class Meta:
        model = Asset

        fields = [
            "asset_tag",
            "name",
            "category",
            "serial_number",
            "department",
            "location",
            "purchase_date",
            "purchase_cost",
            "warranty_until",
            "condition",
            "status",
            "notes",
        ]

        widgets = {
            "purchase_date": forms.DateInput(
                attrs={"type": "date"}
            ),
            "warranty_until": forms.DateInput(
                attrs={"type": "date"}
            ),
            "notes": forms.Textarea(
                attrs={"rows": 3}
            ),
        }

# --------------------------------------------------
# Department form
# --------------------------------------------------

class DepartmentForm(StyledModelForm):

    class Meta:
        model = Department

        fields = [
            "name",
            "code",
            "description",
            "manager",
        ]

        widgets = {
            "description": forms.Textarea(
                attrs={"rows": 3}
            ),
        }


# --------------------------------------------------
# Maintenance request form
# --------------------------------------------------

class MaintenanceRequestForm(StyledModelForm):

    class Meta:
        model = MaintenanceRequest

        fields = [
            "asset",
            "title",
            "description",
            "priority",
        ]

        widgets = {
            "description": forms.Textarea(
                attrs={"rows": 4}
            ),
        }


# --------------------------------------------------
# Work order form
# --------------------------------------------------

class WorkOrderForm(StyledModelForm):

    class Meta:
        model = WorkOrder

        fields = [
            "request",
            "technician",
            "title",
            "instructions",
            "due_date",
        ]

        widgets = {
            "instructions": forms.Textarea(
                attrs={"rows": 4}
            ),
            "due_date": forms.DateInput(
                attrs={"type": "date"}
            ),
        }


# --------------------------------------------------
# Preventive maintenance schedule form
# --------------------------------------------------

class ScheduleForm(StyledModelForm):

    class Meta:
        model = PreventiveSchedule

        fields = [
            "asset",
            "title",
            "frequency",
            "next_due",
            "assigned_technician",
            "active",
            "instructions",
        ]

        widgets = {
            "next_due": forms.DateInput(
                attrs={"type": "date"}
            ),
            "instructions": forms.Textarea(
                attrs={"rows": 3}
            ),
        }


# --------------------------------------------------
# Preventive maintenance inspection form
# --------------------------------------------------

class PreventiveInspectionForm(StyledModelForm):

    class Meta:
        model = PreventiveMaintenanceRecord

        fields = [
            "inspection_date",
            "status",
            "findings",
        ]

        widgets = {
            "inspection_date": forms.DateInput(
                attrs={"type": "date"}
            ),
            "findings": forms.Textarea(
                attrs={
                    "rows": 4,
                    "placeholder": "Describe inspection findings..."
                }
            ),
        }

    def clean(self):

        cleaned_data = super().clean()

        status = cleaned_data.get("status")
        findings = cleaned_data.get("findings")

        if status == "ISSUE_FOUND" and not findings:

            self.add_error(
                "findings",
                "Please describe the issue found during inspection."
            )

        return cleaned_data


# --------------------------------------------------
# Spare part form
# --------------------------------------------------

class SparePartForm(StyledModelForm):

    class Meta:
        model = SparePart

        fields = [
            "sku",
            "name",
            "description",
            "quantity",
            "minimum_quantity",
            "unit_cost",
            "location",
        ]

        widgets = {
            "description": forms.Textarea(
                attrs={"rows": 2}
            ),
        }


# --------------------------------------------------
# Inventory transaction form
# STOCK IN / STOCK OUT / ADJUSTMENT
# --------------------------------------------------

class InventoryTransactionForm(StyledModelForm):

    class Meta:
        model = InventoryTransaction

        fields = [
            "part",
            "transaction_type",
            "quantity",
            "reference",
        ]

        widgets = {
            "reference": forms.TextInput(
                attrs={
                    "placeholder": "e.g. WO-105 or Purchase invoice"
                }
            ),
        }

    def clean_quantity(self):

        quantity = self.cleaned_data.get("quantity")

        if quantity is None or quantity <= 0:

            raise forms.ValidationError(
                "Quantity must be greater than zero."
            )

        return quantity

    def clean(self):

        cleaned_data = super().clean()

        part = cleaned_data.get("part")

        transaction_type = cleaned_data.get(
            "transaction_type"
        )

        quantity = cleaned_data.get("quantity")

        if (
            part
            and transaction_type == "STOCK_OUT"
            and quantity
            and quantity > part.quantity
        ):

            self.add_error(
                "quantity",
                (
                    f"Insufficient stock. "
                    f"Available quantity: {part.quantity}."
                )
            )

        return cleaned_data



# --------------------------------------------------
# Maintenance expense form
# --------------------------------------------------

class ExpenseForm(StyledModelForm):

    amount = forms.DecimalField(
        max_digits=12,
        decimal_places=2,
        min_value=0.01,
        error_messages={
            "min_value": "Expense amount must be greater than zero."
        }
    )

    class Meta:
        model = MaintenanceExpense

        fields = [
            "work_order",
            "category",
            "description",
            "amount",
            "incurred_on",
        ]

        widgets = {
            "description": forms.Textarea(
                attrs={"rows": 3}
            ),
            "incurred_on": forms.DateInput(
                attrs={"type": "date"}
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["work_order"].queryset = (
            WorkOrder.objects
            .exclude(status="CANCELLED")
            .select_related(
                "request",
                "request__asset",
                "technician"
            )
            .order_by("-created_at")
        )

        self.fields["work_order"].help_text = (
            "Select the maintenance work order related to this expense."
        )

# --------------------------------------------------
# User profile form
# --------------------------------------------------

class ProfileForm(StyledModelForm):

    class Meta:
        model = UserProfile

        fields = [
            "role",
            "department",
            "phone",
            "skills",
        ]

        widgets = {
            "skills": forms.Textarea(
                attrs={"rows": 3}
            ),
        }
