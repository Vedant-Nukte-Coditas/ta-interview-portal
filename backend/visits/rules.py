"""Interview time rules shared by the timer (002) and checkout (003) modules."""

from datetime import timedelta

INTERVIEW_LIMIT = timedelta(hours=2)
EXTENSION = timedelta(minutes=15)
MAX_EXTENSIONS = 2
