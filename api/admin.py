from django.contrib import admin
from django.contrib.auth import get_user_model
from import_export import fields, resources
from import_export.admin import ImportExportModelAdmin
from import_export.widgets import DateTimeWidget, ForeignKeyWidget

from .models import Brand, Task

User = get_user_model()


class TaskInline(admin.TabularInline):
    model = Task
    extra = 0
    fields = ("id", "task_name", "status", "designer", "given_at", "submitted_at", "points", "revision_of")
    readonly_fields = ("id",)
    show_change_link = True
    ordering = ("-given_at",)


class BrandResource(resources.ModelResource):
    class Meta:
        model = Brand
        fields = ("id", "name")
        export_order = ("id", "name")
        import_id_fields = ("id",)


class TaskResource(resources.ModelResource):
    brand = fields.Field(
        column_name="brand",
        attribute="brand",
        widget=ForeignKeyWidget(Brand, "name"),
    )
    designer = fields.Field(
        column_name="designer",
        attribute="designer",
        widget=ForeignKeyWidget(User, "username"),
    )
    revision_of = fields.Field(
        column_name="revision_of",
        attribute="revision_of",
        widget=ForeignKeyWidget(Task, "id"),
    )
    given_at = fields.Field(
        column_name="given_at",
        attribute="given_at",
        widget=DateTimeWidget(format="%Y-%m-%d %H:%M:%S"),
    )
    submitted_at = fields.Field(
        column_name="submitted_at",
        attribute="submitted_at",
        widget=DateTimeWidget(format="%Y-%m-%d %H:%M:%S"),
    )

    class Meta:
        model = Task
        fields = (
            "id",
            "brand",
            "task_name",
            "instructions",
            "status",
            "designer",
            "given_at",
            "submitted_at",
            "revision_of",
            "revision_no",
            "revision_count",
            "points",
            "created_at",
            "updated_at",
        )
        export_order = fields
        import_id_fields = ("id",)
        skip_unchanged = True
        report_skipped = True


@admin.register(Brand)
class BrandAdmin(ImportExportModelAdmin):
    resource_class = BrandResource

    list_display = ("name", "task_count")
    search_fields = ("name",)
    ordering = ("name",)
    inlines = [TaskInline]

    def task_count(self, obj):
        return obj.tasks.count()

    task_count.short_description = "Tasks"


@admin.register(Task)
class TaskAdmin(ImportExportModelAdmin):
    resource_class = TaskResource

    list_display = (
        "id",
        "brand",
        "task_name",
        "status",
        "designer",
        "given_at",
        "submitted_at",
        "points",
        "revision_of",
    )
    list_filter = ("brand", "status", "designer", "given_at")
    search_fields = ("id", "task_name", "instructions", "brand__name", "designer__username", "designer__email")
    ordering = ("-given_at",)
    autocomplete_fields = ("brand", "designer", "revision_of")

    readonly_fields = ("id", "created_at", "updated_at")

    fieldsets = (
        ("Core", {"fields": ("id", "brand", "status", "designer")}),
        ("Task Details", {"fields": ("task_name", "instructions")}),
        ("Timeline", {"fields": ("given_at", "submitted_at")}),
        ("Revision", {"fields": ("revision_of", "revision_count")}),
        ("Scoring", {"fields": ("points",)}),
        ("System", {"fields": ("created_at", "updated_at")}),
    )

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related("brand", "designer", "revision_of")
