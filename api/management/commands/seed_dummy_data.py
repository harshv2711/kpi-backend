from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone

from api.models import Brand, Task


class Command(BaseCommand):
    help = "Seed dummy users, brands, tasks, and task revisions."

    def add_arguments(self, parser):
        parser.add_argument(
            "--bulk-tasks",
            type=int,
            default=0,
            help="Create additional pagination test tasks.",
        )

    def handle(self, *args, **options):
        bulk_tasks = max(0, options["bulk_tasks"])
        user_model = get_user_model()

        users_seed = [
            {"username": "ava_designer", "email": "ava@pivot.test", "first_name": "Ava", "last_name": "Shaw"},
            {"username": "liam_creative", "email": "liam@pivot.test", "first_name": "Liam", "last_name": "Cole"},
            {"username": "maya_visuals", "email": "maya@pivot.test", "first_name": "Maya", "last_name": "Rao"},
            {"username": "noah_motion", "email": "noah@pivot.test", "first_name": "Noah", "last_name": "Kerr"},
        ]

        users = {}
        for data in users_seed:
            user, created = user_model.objects.get_or_create(
                username=data["username"],
                defaults={
                    "email": data["email"],
                    "first_name": data["first_name"],
                    "last_name": data["last_name"],
                },
            )
            users[data["username"]] = user
            action = "Created" if created else "Exists"
            self.stdout.write(f"{action} user: {user.username}")

        brand_names = ["Nebula Coffee", "Trailblaze Outdoors", "Bloom & Wild Studio", "Volt Bikes"]
        brands = {}
        for name in brand_names:
            brand, created = Brand.objects.get_or_create(name=name)
            brands[name] = brand
            action = "Created" if created else "Exists"
            self.stdout.write(f"{action} brand: {brand.name}")

        now = timezone.now().replace(microsecond=0)

        task_seed = [
            {
                "brand": "Nebula Coffee",
                "designer": "ava_designer",
                "task_name": "Spring Nitro Campaign Key Visuals",
                "instructions": "Design Instagram carousel and in-store poster for the spring nitro launch.",
                "status": Task.Status.CLIENT_REVIEW,
                "given_days_ago": 12,
                "submitted_days_ago": 10,
                "points": 8,
                "revisions": [
                    {"designer": "ava_designer", "status": Task.Status.REVISION, "points": 2, "submitted_days_ago": 9},
                    {"designer": "maya_visuals", "status": Task.Status.APPROVED, "points": 3, "submitted_days_ago": 8},
                ],
            },
            {
                "brand": "Trailblaze Outdoors",
                "designer": "liam_creative",
                "task_name": "Summit Pack Launch Landing Graphics",
                "instructions": "Create hero and feature section visuals for the new summit backpack product page.",
                "status": Task.Status.DESIGNING,
                "given_days_ago": 7,
                "submitted_days_ago": None,
                "points": 6,
                "revisions": [
                    {"designer": "liam_creative", "status": Task.Status.REVISION, "points": 2, "submitted_days_ago": 5},
                ],
            },
            {
                "brand": "Bloom & Wild Studio",
                "designer": "maya_visuals",
                "task_name": "Festive Bouquet Packaging Mockups",
                "instructions": "Develop three packaging mockups with premium foil and botanical textures.",
                "status": Task.Status.PUBLISHED,
                "given_days_ago": 20,
                "submitted_days_ago": 17,
                "points": 10,
                "revisions": [],
            },
            {
                "brand": "Volt Bikes",
                "designer": "noah_motion",
                "task_name": "Urban Sprint Product Reel Storyboards",
                "instructions": "Storyboard a 20-second launch reel with energetic cuts and city shots.",
                "status": Task.Status.INTERNAL_REVIEW,
                "given_days_ago": 4,
                "submitted_days_ago": 3,
                "points": 7,
                "revisions": [
                    {"designer": "noah_motion", "status": Task.Status.REVISION, "points": 3, "submitted_days_ago": 2},
                ],
            },
        ]

        created_tasks = 0
        created_revisions = 0
        created_bulk_tasks = 0
        created_bulk_revisions = 0

        for item in task_seed:
            brand = brands[item["brand"]]
            designer = users[item["designer"]]
            given_at = now - timedelta(days=item["given_days_ago"])
            submitted_at = (
                now - timedelta(days=item["submitted_days_ago"])
                if item["submitted_days_ago"] is not None
                else None
            )

            task = (
                Task.objects.filter(
                    brand=brand,
                    task_name=item["task_name"],
                    revision_of__isnull=True,
                )
                .order_by("id")
                .first()
            )
            created = task is None

            if created:
                task = Task.objects.create(
                    brand=brand,
                    task_name=item["task_name"],
                    given_at=given_at,
                    instructions=item["instructions"],
                    status=item["status"],
                    designer=designer,
                    submitted_at=submitted_at,
                    points=item["points"],
                )
                created_tasks += 1
            else:
                updated = False
                for attr, value in [
                    ("instructions", item["instructions"]),
                    ("status", item["status"]),
                    ("designer", designer),
                    ("given_at", given_at),
                    ("submitted_at", submitted_at),
                    ("points", item["points"]),
                ]:
                    if getattr(task, attr) != value:
                        setattr(task, attr, value)
                        updated = True
                if updated:
                    task.save()

            self.stdout.write(f"{'Created' if created else 'Exists'} task: {task.task_name}")

            for index, revision_data in enumerate(item["revisions"], start=1):
                revision_submitted_at = (
                    now - timedelta(days=revision_data["submitted_days_ago"])
                    if revision_data["submitted_days_ago"] is not None
                    else None
                )

                revision_defaults = {
                    "brand": brand,
                    "designer": users[revision_data["designer"]],
                    "task_name": task.task_name,
                    "instructions": f"Revision pass {index} for: {item['instructions']}",
                    "status": revision_data["status"],
                    "given_at": given_at + timedelta(days=index),
                    "submitted_at": revision_submitted_at,
                    "points": revision_data["points"],
                }

                revision = (
                    Task.objects.filter(revision_of=task, revision_no=index)
                    .order_by("id")
                    .first()
                )
                rev_created = revision is None

                if rev_created:
                    revision = Task.objects.create(
                        revision_of=task,
                        revision_no=index,
                        **revision_defaults,
                    )
                    created_revisions += 1
                else:
                    updated = False
                    for attr, value in revision_defaults.items():
                        if getattr(revision, attr) != value:
                            setattr(revision, attr, value)
                            updated = True
                    if updated:
                        revision.save()

                self.stdout.write(
                    f"{'Created' if rev_created else 'Exists'} revision: "
                    f"{revision.task_name} (original #{task.id})"
                )

        if bulk_tasks:
            brand_order = list(brands.values())
            user_order = [users["ava_designer"], users["liam_creative"], users["maya_visuals"], users["noah_motion"]]
            statuses = [
                Task.Status.BRIEF_RECEIVED,
                Task.Status.IDEATION,
                Task.Status.DESIGNING,
                Task.Status.INTERNAL_REVIEW,
                Task.Status.CLIENT_REVIEW,
                Task.Status.APPROVED,
                Task.Status.PUBLISHED,
            ]
            creative_types = [
                "Social Ad Set",
                "Packaging Concept",
                "Landing Page Hero",
                "Product Story Reel",
                "Billboard Visual",
                "Email Banner Series",
                "Retail Standee Design",
            ]

            for index in range(1, bulk_tasks + 1):
                brand = brand_order[(index - 1) % len(brand_order)]
                designer = user_order[(index - 1) % len(user_order)]
                status = statuses[(index - 1) % len(statuses)]
                creative_type = creative_types[(index - 1) % len(creative_types)]
                title = f"Pagination Test Task {index:03d} - {creative_type}"
                given_at = now - timedelta(hours=index * 3)
                submitted_at = None if status in {Task.Status.BRIEF_RECEIVED, Task.Status.IDEATION, Task.Status.DESIGNING} else given_at + timedelta(hours=10)

                task, task_created = Task.objects.get_or_create(
                    brand=brand,
                    task_name=title,
                    revision_of__isnull=True,
                    defaults={
                        "instructions": f"Create {creative_type.lower()} for campaign wave {index:03d}.",
                        "status": status,
                        "designer": designer,
                        "given_at": given_at,
                        "submitted_at": submitted_at,
                        "points": (index % 10) + 1,
                    },
                )

                if task_created:
                    created_bulk_tasks += 1

                if index % 4 == 0:
                    rev_index = 1
                    revision, rev_created = Task.objects.get_or_create(
                        revision_of=task,
                        revision_no=rev_index,
                        defaults={
                            "brand": brand,
                            "task_name": task.task_name,
                            "instructions": f"Revision pass {rev_index} for pagination test task {index:03d}.",
                            "status": Task.Status.REVISION,
                            "designer": designer,
                            "given_at": given_at + timedelta(hours=6),
                            "submitted_at": (submitted_at + timedelta(hours=6)) if submitted_at else None,
                            "points": 2,
                        },
                    )
                    if rev_created:
                        created_bulk_revisions += 1

            self.stdout.write(
                self.style.SUCCESS(
                    f"Bulk seed complete. New bulk tasks: {created_bulk_tasks}, "
                    f"new bulk revisions: {created_bulk_revisions}."
                )
            )

        self.stdout.write(
            self.style.SUCCESS(
                f"Seed complete. New tasks: {created_tasks}, new revisions: {created_revisions}, "
                f"new bulk tasks: {created_bulk_tasks}, new bulk revisions: {created_bulk_revisions}."
            )
        )
