from datetime import datetime, timezone

import pytz

APP_TIMEZONE = pytz.timezone("America/Santo_Domingo")


def to_local_time(dt):
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = pytz.utc.localize(dt)
    return dt.astimezone(APP_TIMEZONE)


def format_local_time(dt, fmt="%d/%m/%Y %H:%M"):
    local_dt = to_local_time(dt)
    if local_dt is None:
        return ""
    return local_dt.strftime(fmt)
