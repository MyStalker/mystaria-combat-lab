"""Windows Job Object limits and available physical memory."""

import ctypes
from ctypes import wintypes as w

kernel = ctypes.WinDLL("kernel32", use_last_error=True)
SIZE_T = ctypes.c_size_t
from .resources import GIB, MEMORY_TARGET, MEMORY_CEILING, ACTIVE_PROCESS_LIMIT, SIMULATION_PROCESSES


class BasicLimits(ctypes.Structure):
    _fields_ = [
        ("process_time", ctypes.c_int64), ("job_time", ctypes.c_int64),
        ("flags", w.DWORD), ("min_working_set", SIZE_T), ("max_working_set", SIZE_T),
        ("active_processes", w.DWORD), ("affinity", SIZE_T),
        ("priority", w.DWORD), ("scheduling", w.DWORD),
    ]


class ExtendedLimits(ctypes.Structure):
    _fields_ = [
        ("basic", BasicLimits), ("io", ctypes.c_uint64 * 6),
        ("process_memory", SIZE_T), ("job_memory", SIZE_T),
        ("peak_process", SIZE_T), ("peak_job", SIZE_T),
    ]


class MemoryStatus(ctypes.Structure):
    _fields_ = [("length", w.DWORD), ("load", w.DWORD)] + [
        (name, ctypes.c_uint64) for name in
        ("total", "available", "page_total", "page_available", "virtual_total",
         "virtual_available", "extended")
    ]


class ProcessMemory(ctypes.Structure):
    _fields_ = [("size", w.DWORD), ("page_faults", w.DWORD)] + [
        (name, SIZE_T) for name in ("peak_working_set", "working_set", "peak_paged_pool",
                                  "paged_pool", "peak_nonpaged_pool", "nonpaged_pool",
                                  "pagefile", "peak_pagefile", "private_commit")
    ]


kernel.CreateJobObjectW.argtypes = [w.LPVOID, w.LPCWSTR]
kernel.CreateJobObjectW.restype = w.HANDLE
kernel.SetInformationJobObject.argtypes = [w.HANDLE, ctypes.c_int, w.LPVOID, w.DWORD]
kernel.AssignProcessToJobObject.argtypes = [w.HANDLE, w.HANDLE]
kernel.GetCurrentProcess.restype = w.HANDLE
kernel.SetPriorityClass.argtypes = [w.HANDLE, w.DWORD]
kernel.CloseHandle.argtypes = [w.HANDLE]
kernel.GlobalMemoryStatusEx.argtypes = [ctypes.POINTER(MemoryStatus)]
kernel.K32GetProcessMemoryInfo.argtypes = [w.HANDLE, ctypes.POINTER(ProcessMemory), w.DWORD]
kernel.GetPriorityClass.argtypes = [w.HANDLE]
kernel.GetPriorityClass.restype = w.DWORD
kernel.QueryInformationJobObject.argtypes = [w.HANDLE, ctypes.c_int, w.LPVOID, w.DWORD, ctypes.POINTER(w.DWORD)]
kernel.QueryInformationJobObject.restype = w.BOOL


def checked(result):
    if not result:
        raise ctypes.WinError(ctypes.get_last_error())
    return result


_JOB = None


def configure_worker():
    global _JOB
    process = kernel.GetCurrentProcess()
    checked(kernel.SetPriorityClass(process, 0x4000))  # BELOW_NORMAL_PRIORITY_CLASS
    job = checked(kernel.CreateJobObjectW(None, None))
    limits = ExtendedLimits()
    # JOB_MEMORY | ACTIVE_PROCESS | KILL_ON_JOB_CLOSE: simulation children end with the worker.
    limits.basic.flags = 0x200 | 0x8 | 0x2000
    # The coordinator plus its ordered simulation children (resources.py).
    limits.basic.active_processes = ACTIVE_PROCESS_LIMIT
    limits.job_memory = MEMORY_CEILING
    try:
        checked(kernel.SetInformationJobObject(job, 9, ctypes.byref(limits),
                                                ctypes.sizeof(limits)))
        checked(kernel.AssignProcessToJobObject(job, process))
    except BaseException:
        kernel.CloseHandle(job)
        raise
    # Keep the only handle for the worker's lifetime; the OS closes it on any exit.
    _JOB = job


def protection_report():
    """Observe this process's actual Job Object and priority without changing it."""
    limits=ExtendedLimits();returned=w.DWORD()
    checked(kernel.QueryInformationJobObject(None,9,ctypes.byref(limits),ctypes.sizeof(limits),ctypes.byref(returned)))
    priority=checked(kernel.GetPriorityClass(kernel.GetCurrentProcess()))
    return dict(verified=True,priority_class=priority,below_normal=priority==0x4000,
        job_limit_flags=limits.basic.flags,job_memory_ceiling_bytes=limits.job_memory,
        memory_ceiling_enabled=bool(limits.basic.flags & 0x200),
        kill_on_close=bool(limits.basic.flags & 0x2000),
        active_process_limit=limits.basic.active_processes,
        active_process_limit_enabled=bool(limits.basic.flags & 0x8),
        application_memory_target_bytes=MEMORY_TARGET,simulation_processes=SIMULATION_PROCESSES,
        application_memory_target_scope='configured admission/pacing threshold; distinct from observed OS Job Object ceiling')


def memory_available():
    status = MemoryStatus()
    status.length = ctypes.sizeof(status)
    checked(kernel.GlobalMemoryStatusEx(ctypes.byref(status)))
    return status.available


def private_commit():
    counters = ProcessMemory()
    counters.size = ctypes.sizeof(counters)
    checked(kernel.K32GetProcessMemoryInfo(kernel.GetCurrentProcess(), ctypes.byref(counters),
                                            counters.size))
    return counters.private_commit


def memory_usage():
    counters = ProcessMemory()
    counters.size = ctypes.sizeof(counters)
    checked(kernel.K32GetProcessMemoryInfo(kernel.GetCurrentProcess(), ctypes.byref(counters),
                                         counters.size))
    return {"private_commit_bytes": counters.private_commit,
            "process_peak_commit_bytes": counters.peak_pagefile,
            "peak_working_set_bytes": counters.peak_working_set}
