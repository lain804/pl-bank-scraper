import time
from functools import wraps

from loguru import logger


def measure_time(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        time_start = time.perf_counter()
        try:
            return f(*args, **kwargs)
        finally:
            time_end = time.perf_counter()
            elapsed = time_end - time_start
            logger.info(f"{f.__name__} took {elapsed:0.3f}s")
    return wrapper
