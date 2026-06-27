import threading
from concurrent.futures import ThreadPoolExecutor
from typing import Callable, TypeVar

T = TypeVar("T")

_request_executor = ThreadPoolExecutor(max_workers=8, thread_name_prefix="url_shortener_req")
_io_executor = ThreadPoolExecutor(max_workers=8, thread_name_prefix="url_shortener_io")
_creation_lock = threading.RLock()


def run_in_thread(func: Callable[..., T], /, *args, **kwargs) -> T:
    future = _request_executor.submit(func, *args, **kwargs)
    return future.result()


def get_io_executor() -> ThreadPoolExecutor:
    return _io_executor


def creation_lock() -> threading.RLock:
    return _creation_lock
