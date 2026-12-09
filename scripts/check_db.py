"""Verify the configured database from the current network context."""

import sys

from app.core.config import database_url
from app.db.session import make_engine
from app.services.operations import database_ready

try:
    url = database_url()
    engine = make_engine(url)
except (ValueError, ImportError):
    sys.exit("Check DATABASE_URL and the installed driver")
try:
    if not database_ready(engine):
        sys.exit("Could not reach database from this process")
    print(f"{url.get_backend_name()}: SELECT 1 succeeded")
finally:
    engine.dispose()
