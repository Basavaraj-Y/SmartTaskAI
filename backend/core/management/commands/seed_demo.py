"""Create a private demonstration workspace without changing existing accounts."""
import os
import secrets
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from core.ml import predict_completion, predict_delay, predict_priority
from core.models import Project, Task


class Command(BaseCommand):
    help = "Create synthetic demo projects and run all three local models."

    @transaction.atomic
    def handle(self, **options):
        user_model = get_user_model()
        email = "demo@smarttask.example"
        if user_model.objects.filter(email__iexact=email).exists():
            self.stdout.write("Demo email already exists. No changes made.")
            return
        password = os.getenv("SMARTTASK_DEMO_PASSWORD")
        if not password or len(password) < 16:
            raise CommandError("Set SMARTTASK_DEMO_PASSWORD to at least 16 characters.")
        owner = user_model.objects.create_user(email, email, password, first_name="Asha")
        team = [owner]
        for name in ("Mira", "Dev"):
            address = f"{name.lower()}-{secrets.token_hex(5)}@smarttask.example"
            team.append(user_model.objects.create_user(address, address, None, first_name=name))
        today = timezone.localdate()
        plans = [
            ("Campus portal", 3, 1, 3, 5, [
                "Map student account permissions", "Fix login failure after password reset",
                "Repair duplicate enrolment records", "Add course search filters",
                "Test registration under load", "Document the rollback procedure"]),
            ("Library mobile app", 10, 3, 1, 3, [
                "Design the book detail screen", "Add barcode scanning",
                "Cache recent searches", "Fix offline renewal errors",
                "Add reservation reminders", "Review accessibility labels"]),
            ("Analytics dashboard", 28, 4, 0, 2, [
                "Define event schema", "Build daily aggregates", "Add date range filter",
                "Check totals against source records", "Export reports as CSV",
                "Improve chart legends"]),
        ]
        for name, days, done, late, complexity, titles in plans:
            project = Project.objects.create(
                name=name, deadline=today + timedelta(days=days), owner=owner,
                description="Synthetic demonstration workspace",
            )
            project.members.add(*team[1:])
            for i, title in enumerate(titles):
                kind = "bug" if title.startswith(("Fix", "Repair")) else "improvement"
                priority = predict_priority(title, kind)["priority"]
                duration = predict_completion(complexity, i + 3, len(team), i % 3)
                status = "done" if i < done else "in_progress" if i == done else "todo"
                offset = -1 if i < done + late else min(days, 1 + (i - done) * 3)
                Task.objects.create(
                    project=project, title=title, description=f"{title} for {name}.",
                    created_by=owner, assignee=team[i % 3], task_type=kind,
                    priority=priority, estimated_days=max(1, round(duration["estimated_days"])),
                    status=status, due_date=today + timedelta(days=offset),
                )
            result = predict_delay(project.progress, done, len(titles) - done, days, late, complexity)
            self.stdout.write(f"{name} (complexity {complexity}): {result['forecast']}")
