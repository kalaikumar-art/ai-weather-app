import time

MAX_REQUESTS = 5
WINDOW_SECONDS = 60
request_times = []

def allow_request():
    now = time.monotonic()
    while request_times and now - request_times[0] >= WINDOW_SECONDS:
        request_times.pop(0)
    if len(request_times) >= MAX_REQUESTS:
        return False
    request_times.append(now)
    return True