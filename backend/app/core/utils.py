from datetime import datetime, timezone, timedelta

def get_now():
    # Return Beijing time (UTC+8)
    return datetime.now(timezone(timedelta(hours=8)))
