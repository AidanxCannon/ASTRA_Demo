"""Thread/process pools for offloading heavy work."""

from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor

_threads = ThreadPoolExecutor(max_workers=4)
_processes = ProcessPoolExecutor(max_workers=2)


def run_io(fn, *args, **kwargs):
    return _threads.submit(fn, *args, **kwargs)


def run_cpu(fn, *args, **kwargs):
    return _processes.submit(fn, *args, **kwargs)


__all__ = ["run_io", "run_cpu"]
