import logging
import time

from django.core.management.base import BaseCommand
from django.db import close_old_connections

from interview_timer.services import process_next_due_visit

logger = logging.getLogger(__name__)

POLL_SECONDS = 15


class Command(BaseCommand):
    help = "Apply interview extensions and send reminders. Runs until stopped."

    def add_arguments(self, parser):
        parser.add_argument("--once", action="store_true", help="Run a single pass and exit.")

    def handle(self, *args, **options):
        while True:
            self.run_pass()
            if options["once"]:
                return
            time.sleep(POLL_SECONDS)

    def run_pass(self):
        """Handle every due visit. A failing step is logged and retried on the next pass."""
        close_old_connections()  # this process outlives any single connection
        try:
            while process_next_due_visit():
                pass
        except Exception:
            logger.exception("Timer worker step failed; will retry on the next pass")
