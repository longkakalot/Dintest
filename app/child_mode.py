from datetime import datetime, timedelta, timezone


VIETNAM_TIME = timezone(timedelta(hours=7))


def current_year():
    return datetime.now(VIETNAM_TIME).year


def uses_child_interface(age):
    return type(age) is int and 10 <= age <= 13
