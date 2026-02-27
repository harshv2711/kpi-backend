from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models, transaction
import re


class Brand(models.Model):
    name = models.CharField(max_length=255, unique=True)

    class Meta:
        ordering = ["name"]
        indexes = [models.Index(fields=["name"])]

    def __str__(self):
        return self.name


class Task(models.Model):
    class Status(models.TextChoices):
        BRIEF_RECEIVED = "brief_received", "Brief Received"
        IDEATION = "ideation", "Ideation"
        DESIGNING = "designing", "Designing"
        INTERNAL_REVIEW = "internal_review", "Internal Review"
        CLIENT_REVIEW = "client_review", "Client Review"
        REVISION = "revision", "Revision"
        APPROVED = "approved", "Approved"
        PUBLISHED = "published", "Published"

    brand = models.ForeignKey(
        Brand,
        on_delete=models.PROTECT,
        related_name="tasks",
    )

    revision_of = models.ForeignKey(
        "self",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="revisions",
    )

    # Revision number per original task (only for revision tasks)
    revision_no = models.PositiveIntegerField(null=True, blank=True)

    task_name = models.CharField(max_length=255, blank=True)
    instructions = models.TextField(blank=True)

    status = models.CharField(
        max_length=50,
        choices=Status.choices,
        default=Status.BRIEF_RECEIVED,
    )

    designer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="design_tasks",
    )

    given_at = models.DateTimeField()
    submitted_at = models.DateTimeField(null=True, blank=True)

    # Originals: total revisions under them
    # Revisions: their own revision number (1/2/3...)
    revision_count = models.PositiveIntegerField(default=0)

    points = models.PositiveIntegerField(default=0)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-given_at"]
        indexes = [
            models.Index(fields=["brand"]),
            models.Index(fields=["status"]),
            models.Index(fields=["designer"]),
            models.Index(fields=["given_at"]),
            models.Index(fields=["revision_of"]),
            models.Index(fields=["revision_no"]),
        ]

    def clean(self):
        if self.pk and self.revision_of_id == self.pk:
            raise ValidationError({"revision_of": "A task cannot be a revision of itself."})

        if not self.revision_of_id and not (self.task_name or "").strip():
            raise ValidationError({"task_name": "Task name is required for non-revision tasks."})

        if self.revision_of_id and self.brand_id:
            if self.revision_of.brand_id != self.brand_id:
                raise ValidationError(
                    {"revision_of": "Revision task must belong to the same brand as the original task."}
                )

    def _sync_original_revision_count(self, original_id: int):
        count = Task.objects.filter(revision_of_id=original_id).count()
        Task.objects.filter(id=original_id).update(revision_count=count)

    def save(self, *args, **kwargs):
        old_revision_of_id = None
        if self.pk:
            old_revision_of_id = (
                Task.objects.filter(pk=self.pk)
                .values_list("revision_of_id", flat=True)
                .first()
            )

        if self.revision_of_id:
            if not self.brand_id:
                self.brand = self.revision_of.brand

            base_name = (self.task_name or "").strip()
            if not base_name:
                base_name = (self.revision_of.task_name or "").strip() or "Untitled Task"

            base_name = re.sub(r"^Revision(\s+\d+)?\s*:\s*", "", base_name).strip()

            with transaction.atomic():
                original = Task.objects.select_for_update().get(pk=self.revision_of_id)

                if self.revision_no is None:
                    last_no = (
                        Task.objects.filter(revision_of=original)
                        .exclude(revision_no__isnull=True)
                        .aggregate(models.Max("revision_no"))
                        .get("revision_no__max")
                        or 0
                    )
                    self.revision_no = last_no + 1

                # ✅ NEW: keep revision_count meaningful for revision tasks
                self.revision_count = self.revision_no

                self.task_name = f"Revision {self.revision_no}: {base_name}"

                if self.status == self.Status.BRIEF_RECEIVED:
                    self.status = self.Status.REVISION

        self.full_clean()
        super().save(*args, **kwargs)

        if self.revision_of_id:
            self._sync_original_revision_count(self.revision_of_id)

        if old_revision_of_id and old_revision_of_id != self.revision_of_id:
            self._sync_original_revision_count(old_revision_of_id)

    def delete(self, *args, **kwargs):
        original_id = self.revision_of_id
        super().delete(*args, **kwargs)

        if original_id:
            self._sync_original_revision_count(original_id)

    def __str__(self):
        return f"#{self.id} | {self.brand.name} | {self.task_name}"