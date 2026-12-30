import os
DB_PATH = os.getenv("PA_DB_PATH", os.path.join(os.path.dirname(__file__), "standalone.db"))
ON_TIME_MIN = 60       # taken up to this many minutes after due = "taken"
MISSED_AFTER_MIN = 240 # pending longer than this = "missed"
REFILL_LEAD_DAYS = 5
LOW_DAYS = 7
