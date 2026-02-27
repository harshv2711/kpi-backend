from django.contrib import admin
from .models import Brand, Task


class TaskInline(admin.TabularInline):
    model = Task
    extra = 0
    fields = ("id", "task_name", "status", "designer", "given_at", "submitted_at", "points", "revision_of")
    readonly_fields = ("id",)
    show_change_link = True
    ordering = ("-given_at",)


@admin.register(Brand)
class BrandAdmin(admin.ModelAdmin):
    list_display = ("name", "task_count")
    search_fields = ("name",)
    ordering = ("name",)
    inlines = [TaskInline]

    def task_count(self, obj):
        return obj.tasks.count()

    task_count.short_description = "Tasks"


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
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