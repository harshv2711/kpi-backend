from rest_framework import serializers
from .models import Brand, Task


class BrandSerializer(serializers.ModelSerializer):
    task_count = serializers.SerializerMethodField()

    class Meta:
        model = Brand
        fields = ["id", "name", "task_count"]

    def get_task_count(self, obj):
        # Prefer annotated value from queryset, fallback for create/update responses.
        return getattr(obj, "task_count", obj.tasks.count())

    def validate_name(self, value):
        cleaned = value.strip()
        if not cleaned:
            raise serializers.ValidationError("Brand name cannot be empty.")

        qs = Brand.objects.filter(name__iexact=cleaned)
        if self.instance is not None:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError("Brand with this name already exists.")

        return cleaned


class TaskSerializer(serializers.ModelSerializer):
    brand_name = serializers.CharField(source="brand.name", read_only=True)
    designer_name = serializers.CharField(source="designer.get_username", read_only=True)
    revisions_count = serializers.IntegerField(source="revisions.count", read_only=True)

    class Meta:
        model = Task
        fields = [
            "id",
            "brand",
            "brand_name",
            "revision_of",
            "revision_no",
            "revision_count",
            "task_name",
            "instructions",
            "status",
            "designer",
            "designer_name",
            "given_at",
            "submitted_at",
            "points",
            "revisions_count",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["revision_no", "revision_count", "created_at", "updated_at"]

    def validate(self, attrs):
        """
        Optional: make UX better for revisions.
        If revision_of is set, brand can be omitted and will be auto-filled in model.save().
        """
        return attrs
