"""Portable worker resource policy shared by the Windows Job Object, diagnostics and gates.

Author direction, December 9, 2026: use more CPU cores and remove deliberate
pacing sleeps. GPU VRAM is unused by this CPU-only engine and is not configured here.
"""
import os

GIB=1024**3
MAX_SIMULATION_PROCESSES=16


def default_processes(cpus=None):
    """Half of the logical processors, at least 1 and at most 16."""
    cpus=cpus if cpus is not None else (os.cpu_count() or 2)
    return max(1,min(MAX_SIMULATION_PROCESSES,cpus//2))


def simulation_processes():
    """Simulation child processes; MYSTARIA_SIMULATION_PROCESSES overrides within 1..16."""
    value=os.environ.get('MYSTARIA_SIMULATION_PROCESSES')
    if value is None:return default_processes()
    if not value.isdigit() or not 1<=int(value)<=MAX_SIMULATION_PROCESSES:
        raise ValueError('MYSTARIA_SIMULATION_PROCESSES must be an integer from 1 to 16')
    return int(value)


SIMULATION_PROCESSES=simulation_processes()
# The worker process itself plus its simulation children share one Job Object.
ACTIVE_PROCESS_LIMIT=SIMULATION_PROCESSES+1
# Admission/pacing threshold for the coordinating worker process (unchanged).
MEMORY_TARGET=4*GIB
# Whole-job commit ceiling: the original 6 GiB plus 1 GiB per extra simulation child.
MEMORY_CEILING=6*GIB+(SIMULATION_PROCESSES-1)*GIB
