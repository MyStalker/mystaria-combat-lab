"""Small Windows-only helpers. Never inspect or print process environments."""
import ctypes as c
from ctypes import wintypes as w
import subprocess

k = c.WinDLL('kernel32', use_last_error=True)
k.OpenProcess.argtypes = [w.DWORD, w.BOOL, w.DWORD]
k.OpenProcess.restype = w.HANDLE
k.CloseHandle.argtypes = [w.HANDLE]
k.GetProcessTimes.argtypes = [w.HANDLE] + [c.POINTER(w.FILETIME)] * 4
k.GetExitCodeProcess.argtypes = [w.HANDLE, c.POINTER(w.DWORD)]
k.QueryFullProcessImageNameW.argtypes = [w.HANDLE, w.DWORD, w.LPWSTR, c.POINTER(w.DWORD)]


def identity(pid):
    handle = k.OpenProcess(0x1000, False, pid)
    if not handle:
        return None
    try:
        exit_code = w.DWORD()
        if not k.GetExitCodeProcess(handle, c.byref(exit_code)) or exit_code.value != 259:
            return None
        times = [w.FILETIME() for _ in range(4)]
        if not k.GetProcessTimes(handle, *[c.byref(t) for t in times]):
            return None
        return (times[0].dwHighDateTime << 32) | times[0].dwLowDateTime
    finally:
        k.CloseHandle(handle)


class Entry(c.Structure):
    _fields_ = [('size', w.DWORD), ('usage', w.DWORD), ('pid', w.DWORD),
               ('heap', c.c_size_t), ('module', w.DWORD), ('threads', w.DWORD),
               ('parent', w.DWORD), ('priority', w.LONG), ('flags', w.DWORD),
               ('exe', w.WCHAR * 260)]


class UnicodeString(c.Structure):
    _fields_ = [('length', w.USHORT), ('maximum', w.USHORT), ('buffer', c.c_void_p)]


def processes():
    """Return only Python/tunnel executable identities and command arguments."""
    k.CreateToolhelp32Snapshot.argtypes = [w.DWORD, w.DWORD]
    k.CreateToolhelp32Snapshot.restype = w.HANDLE
    k.Process32FirstW.argtypes = [w.HANDLE, c.POINTER(Entry)]
    k.Process32NextW.argtypes = [w.HANDLE, c.POINTER(Entry)]
    nt = c.WinDLL('ntdll')
    nt.NtQueryInformationProcess.argtypes = [w.HANDLE, w.ULONG, c.c_void_p, w.ULONG,
                                           c.POINTER(w.ULONG)]
    shell = c.WinDLL('shell32')
    shell.CommandLineToArgvW.argtypes = [w.LPCWSTR, c.POINTER(c.c_int)]
    shell.CommandLineToArgvW.restype = c.POINTER(w.LPWSTR)
    k.LocalFree.argtypes = [c.c_void_p]
    snapshot = k.CreateToolhelp32Snapshot(2, 0)
    if snapshot == c.c_void_p(-1).value:
        raise RuntimeError('Windows cannot list processes. No services were started.')
    result = []
    try:
        entry = Entry(size=c.sizeof(Entry))
        more = k.Process32FirstW(snapshot, c.byref(entry))
        while more:
            if entry.exe.lower() in ('python.exe', 'pythonw.exe', 'tunnel-client.exe'):
                handle = k.OpenProcess(0x1000, False, entry.pid)
                path, args = None, None
                if handle:
                    try:
                        buf, size = c.create_unicode_buffer(32768), w.DWORD(32768)
                        if k.QueryFullProcessImageNameW(handle, 0, buf, c.byref(size)):
                            path = buf.value
                        needed = w.ULONG()
                        nt.NtQueryInformationProcess(handle, 60, None, 0, c.byref(needed))
                        if 0 < needed.value < 1024 * 1024:
                            raw = c.create_string_buffer(needed.value)
                            if nt.NtQueryInformationProcess(handle, 60, raw, len(raw), c.byref(needed)) == 0:
                                value = c.cast(raw, c.POINTER(UnicodeString)).contents
                                text = c.wstring_at(value.buffer, value.length // 2)
                                count = c.c_int()
                                argv = shell.CommandLineToArgvW(text, c.byref(count))
                                if argv:
                                    args = list(argv[:count.value])
                                    k.LocalFree(argv)
                    finally:
                        k.CloseHandle(handle)
                result.append(dict(pid=entry.pid, name=entry.exe.lower(), path=path, args=args))
            more = k.Process32NextW(snapshot, c.byref(entry))
    finally:
        k.CloseHandle(snapshot)
    return result


class Blob(c.Structure):
    _fields_ = [('size', w.DWORD), ('data', c.POINTER(c.c_ubyte))]


def protect(data, decrypt=False):
    """DPAPI CurrentUser, UI forbidden; ciphertext is portable only with this profile."""
    crypt = c.WinDLL('crypt32', use_last_error=True)
    buf = c.create_string_buffer(data)
    source = Blob(len(data), c.cast(buf, c.POINTER(c.c_ubyte)))
    output = Blob()
    fn = crypt.CryptUnprotectData if decrypt else crypt.CryptProtectData
    fn.argtypes = [c.POINTER(Blob), c.c_void_p, c.c_void_p, c.c_void_p,
                   c.c_void_p, w.DWORD, c.POINTER(Blob)]
    if not fn(c.byref(source), None, None, None, None, 1, c.byref(output)):
        raise RuntimeError('Windows could not unlock the saved key. Use Replace credentials under your Windows account.')
    try:
        return c.string_at(output.data, output.size)
    finally:
        c.memset(output.data, 0, output.size)
        k.LocalFree.argtypes = [c.c_void_p]
        k.LocalFree(output.data)


def hidden_console():
    startup = subprocess.STARTUPINFO()
    startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    startup.wShowWindow = 0
    return dict(creationflags=subprocess.CREATE_NEW_CONSOLE, startupinfo=startup)


def interrupt_group(pid):
    # Called only in a supervisor console whose child is a new process group.
    if not k.GenerateConsoleCtrlEvent(1, pid):
        raise RuntimeError('Windows could not deliver the tunnel shutdown signal.')


def child_job():
    # Supervisor owns this handle for its lifetime. Its exit cannot orphan adapters.
    from .windows import ExtendedLimits, checked
    k.CreateJobObjectW.argtypes = [w.LPVOID, w.LPCWSTR]
    k.CreateJobObjectW.restype = w.HANDLE
    k.GetCurrentProcess.restype = w.HANDLE
    k.SetInformationJobObject.argtypes = [w.HANDLE, c.c_int, w.LPVOID, w.DWORD]
    k.AssignProcessToJobObject.argtypes = [w.HANDLE, w.HANDLE]
    job = checked(k.CreateJobObjectW(None, None))
    limits = ExtendedLimits()
    limits.basic.flags = 0x2000  # KILL_ON_JOB_CLOSE, no changes to worker limits
    try:
        checked(k.SetInformationJobObject(job, 9, c.byref(limits), c.sizeof(limits)))
        checked(k.AssignProcessToJobObject(job, k.GetCurrentProcess()))
    except BaseException:
        k.CloseHandle(job)
        raise
    return job  # intentionally retained until process exit
