import random

from django.core.management.base import BaseCommand

from triage.tasks import charge_customer, generate_report, send_webhook, sync_inventory


class Command(BaseCommand):
    help = "Runs the demo tasks a bunch of times so failures cluster into a few fingerprints, for demoing the dashboard."

    def add_arguments(self, parser):
        parser.add_argument("--runs", type=int, default=80)
        parser.add_argument("--seed", type=int, default=None)

    def handle(self, *args, **options):
        if options["seed"] is not None:
            random.seed(options["seed"])

        runs = options["runs"]
        failures = 0

        for _ in range(runs):
            choice = random.random()
            # .apply() always runs the task synchronously in this process
            # (regardless of CELERY_TASK_ALWAYS_EAGER), which is what lets
            # this command work the same with or without a broker running.
            if choice < 0.35:
                amount = random.choice([1000, 2500, 75000, 120000, 5000])
                result = charge_customer.apply(args=[random.randint(1, 500), amount], throw=False)
            elif choice < 0.60:
                url = random.choice(
                    ["https://api.partner.com/hooks", "http://internal.svc/hooks", "https://internal-billing/hooks"]
                )
                result = send_webhook.apply(args=[url, {"event": "order.created"}], throw=False)
            elif choice < 0.85:
                config = random.choice([{"region": "us-east"}, {"format": "pdf"}, {"region": "eu-west"}])
                result = generate_report.apply(args=[config], throw=False)
            else:
                warehouse = random.choice([1, 2, 0, 3])
                result = sync_inventory.apply(args=[f"SKU-{random.randint(100, 999)}", warehouse], throw=False)

            if result.failed():
                failures += 1

        self.stdout.write(self.style.SUCCESS(f"Ran {runs} demo task invocations, {failures} failed."))
        self.stdout.write("Open the dashboard to see them grouped into fingerprint clusters.")
