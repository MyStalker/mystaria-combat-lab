"""Windows desktop launcher. No third-party packages and no changes to MCP transport."""
import argparse
from contextlib import closing
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import threading
import time
import uuid

from . import store
from .lifecycle import read_json, write_json, LAUNCH_VARIABLE
from . import launcher_windows as win

PROJECT = Path(__file__).resolve().parent.parent
PYTHON = Path(r'C:\Python315\python.exe')
TUNNEL = Path(r'C:\AI_Stuff\Combat Test Tunnel\tunnel-client-v0.0.20-windows-amd64\tunnel-client.exe')
PROFILE = 'mystaria-combat-lab'
CONFIG = Path(os.environ['APPDATA']) / 'tunnel-client' / (PROFILE + '.yaml')
BACKGROUND = []


def root():
    return store.data_dir()


def valid(record):
    return bool(record.get('created') and win.identity(record.get('pid', 0)) == record['created'])


def launched_by(record, child, launch):
    """True only for the live worker this launch created: same PID, or the
    interpreter a venv redirector started for it, identified by the nonce."""
    return valid(record) and (record.get('pid') == child.pid or record.get('launch') == launch)


def validation():
    missing = [str(p) for p in (PYTHON, TUNNEL, CONFIG, PROJECT / 'run_mcp.py',
                               PROJECT / 'combat_lab' / 'worker.py') if not p.is_file()]
    if missing:
        raise RuntimeError('Missing installation file(s):\n' + '\n'.join(missing) +
                           '\nRestore these files or correct the paths in combat_lab/launcher.py.')


def database_status():
    path = root() / 'experiments.sqlite3'
    if not path.exists():
        return dict(online=False, running=0, queued=0, records=0)
    try:
        with closing(sqlite3.connect(path.as_uri() + '?mode=ro', uri=True, timeout=2)) as db:
            beat = db.execute('SELECT heartbeat FROM worker').fetchone()
            counts = dict(db.execute('SELECT state,count(*) FROM jobs GROUP BY state'))
    except sqlite3.OperationalError as error:
        # First start may observe the file between sqlite connect and CREATE TABLE.
        # Report not-yet-online and let the existing bounded startup poll continue.
        if str(error) not in ('no such table: worker', 'no such table: jobs'):
            raise
        return dict(online=False, running=0, queued=0, records=0)
    return dict(online=bool(beat and 0 <= time.time() - beat[0] < store.STALE_SECONDS),
                running=counts.get('running', 0), queued=counts.get('queued', 0),
                records=sum(counts.values()))


def has_option(args, option, value):
    return any(arg == option + '=' + value or
               (arg == option and i + 1 < len(args) and args[i + 1] == value)
               for i, arg in enumerate(args))


def tunnels():
    dedicated, unknown = [], []
    for process in win.processes():
        if process['name'] != 'tunnel-client.exe':
            continue
        args = process['args']
        if args is None:
            unknown.append(process['pid'])
        elif 'run' in args:
            if (has_option(args, '--profile', PROFILE) or
                    any(has_option(args, '--profile-file', value)
                        for value in (str(CONFIG), str(CONFIG).replace('\\', '/')))):
                dedicated.append(process)
            elif not any(arg == '--profile' or arg.startswith('--profile=') or
                         arg == '--profile-file' or arg.startswith('--profile-file=')
                         for arg in args):
                # Scope may come from its environment, which we never read for secrets.
                unknown.append(process['pid'])
    return dedicated, unknown


def listening_urls(pid):
    # Inspect ownership rather than trusting a port that a Battleboard may use.
    output = subprocess.run(['netstat.exe', '-ano', '-p', 'TCP'], capture_output=True,
                            text=True, creationflags=subprocess.CREATE_NO_WINDOW,
                            timeout=5, check=True).stdout
    urls = []
    for line in output.splitlines():
        parts = line.split()
        if len(parts) == 5 and parts[0] == 'TCP' and parts[2].endswith(':0') and parts[4] == str(pid):
            address = parts[1]
            if address.startswith('127.0.0.1:'):
                urls.append('http://' + address)
    return urls


def ready(pid):
    try:
        for url in listening_urls(pid):
            # Use the client's documented readiness checker, including successful polling.
            checked = subprocess.run([str(TUNNEL), 'health', '--url', url, '--pid', str(pid),
                                      '--require-control-plane-poll', '--json'],
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                     creationflags=subprocess.CREATE_NO_WINDOW, timeout=6)
            if checked.returncode == 0:
                return True
    except (OSError, subprocess.SubprocessError):
        pass
    return False


def status():
    db = database_status()
    found, unknown = tunnels()
    connected = len(found) == 1 and ready(found[0]['pid'])
    missing = [str(p) for p in (PYTHON, TUNNEL, CONFIG, PROJECT / 'run_mcp.py') if not p.is_file()]
    return dict(worker=db, tunnel_pids=[p['pid'] for p in found],
                uninspectable_tunnels=unknown, tunnel_ready=connected,
                mcp_expected=bool(db['online'] and connected and not missing), missing=missing,
                credential_saved=(root() / 'runtime-key.dpapi').exists())


def describe(s):
    db = s['worker']
    return '\n'.join([
        'Worker: ' + ('healthy' if db['online'] else 'offline or heartbeat unavailable'),
        'Tunnel process: ' + (', '.join(map(str, s['tunnel_pids'])) or 'not detected'),
        'Tunnel connection: ' + ('ready; successful control-plane polling' if s['tunnel_ready'] else 'not verified ready'),
        'ChatGPT MCP: ' + ('should be available through the existing plugin' if s['mcp_expected'] else 'not ready'),
        f"Experiments: {db['records']} saved, {db['running']} running, {db['queued']} queued",
        'Saved runtime key: ' + ('yes (Windows user encryption)' if s['credential_saved'] else 'no; prompted on next tunnel start'),
        'Missing files: ' + (', '.join(s['missing']) or 'none'),
        ('Windows could not inspect some tunnel processes; startup will refuse duplicates.' if s['uninspectable_tunnels'] else ''),
    ]).strip()


def save_key(key):
    if not key or not key.strip():
        raise RuntimeError('The runtime key was empty. Nothing was saved.')
    path = root() / 'runtime-key.dpapi'
    encrypted = win.protect(key.encode('utf-8'))
    temporary = path.with_suffix('.tmp')
    temporary.write_bytes(encrypted)
    # Verify decryption before replacing a working saved credential.
    if win.protect(temporary.read_bytes(), decrypt=True).decode('utf-8') != key:
        temporary.unlink(missing_ok=True)
        raise RuntimeError('Windows credential verification failed. The previous key is unchanged.')
    temporary.replace(path)


def request_stop(kind):
    record = read_json(root() / (kind + '-runtime.json'))
    if not valid(record):
        return None
    write_json(root() / (kind + '-stop.json'), dict(token=record['token']))
    return record


def wait_stopped(record, timeout=25):
    deadline = time.monotonic() + timeout
    while valid(record):
        if time.monotonic() > deadline:
            raise RuntimeError('A component did not stop in time. Check status; no unrelated processes were terminated.')
        time.sleep(.15)


class OperationLock:
    def __enter__(self):
        import msvcrt
        self.file = (root() / 'launcher.lock').open('a+b')
        try:
            self.file.seek(0)
            msvcrt.locking(self.file.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            self.file.close()
            raise RuntimeError('Another Combat Lab start or stop is in progress. Wait a moment, then check status.')
        return self

    def __exit__(self, *args):
        self.file.close()


def start():
    # Retain process handles while this status window is open; reap exited children.
    BACKGROUND[:] = [p for p in BACKGROUND if p.poll() is None]
    with OperationLock():
        validation()
        found, unknown = tunnels()
        if unknown or len(found) > 1:
            raise RuntimeError('Existing tunnel processes cannot be identified safely, or multiple Combat Lab tunnels exist. '
                               'No new tunnel was started. Close only the old Combat Lab tunnel window and retry.')
        if not found and not (root() / 'runtime-key.dpapi').is_file():
            raise RuntimeError('Save the tunnel runtime key using Replace credentials, then click Start.')
        worker_started = False
        supervisor_started = False
        try:
            if not database_status()['online']:
                # The worker lock is the final duplicate guard, including older manual workers.
                launch = uuid.uuid4().hex
                environment = {k: v for k, v in os.environ.items()
                               if k not in ('CONTROL_PLANE_API_KEY', 'OPENAI_API_KEY')}
                environment[LAUNCH_VARIABLE] = launch
                with (root() / 'worker-launch.log').open('w', encoding='utf-8') as log:
                    child = subprocess.Popen([str(PYTHON), '-m', 'combat_lab.worker'], cwd=PROJECT,
                                             stdin=subprocess.DEVNULL, stdout=log, stderr=log,
                                             creationflags=subprocess.CREATE_NO_WINDOW,
                                             env=environment)
                BACKGROUND.append(child)
                deadline = time.monotonic() + 12
                while not database_status()['online']:
                    if child.poll() is not None or time.monotonic() > deadline:
                        if child.poll() is None:
                            record = read_json(root() / 'worker-runtime.json')
                            if launched_by(record, child, launch):
                                request_stop('worker')
                                wait_stopped(record)
                            else:
                                # Only the exact child we just created; never a discovered process.
                                child.terminate()
                                child.wait(timeout=5)
                        raise RuntimeError('The worker could not start. Check worker-launch.log in the data folder. '
                                           'Windows must allow its existing 6 GiB memory ceiling.')
                    time.sleep(.15)
                record = read_json(root() / 'worker-runtime.json')
                worker_started = launched_by(record, child, launch)
            if not found:
                previous = read_json(root() / 'tunnel-runtime.json')
                if valid(previous):
                    raise RuntimeError('The tunnel is still starting or stopping. Wait a moment and check status.')
                (root() / 'tunnel-error.json').unlink(missing_ok=True)
                child = subprocess.Popen([str(PYTHON), '-m', 'combat_lab.launcher', '--supervise-tunnel'],
                                         cwd=PROJECT, stdin=subprocess.DEVNULL,
                                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                         **win.hidden_console())
                BACKGROUND.append(child)
                supervisor_started = True
            deadline = time.monotonic() + 45
            while True:
                found, unknown = tunnels()
                if len(found) == 1 and ready(found[0]['pid']):
                    return status()
                error = read_json(root() / 'tunnel-error.json') if supervisor_started else {}
                if error or (supervisor_started and child.poll() is not None):
                    raise RuntimeError('The tunnel failed to start or connect. Verify the saved key has Tunnels Read + Use, '
                                       'your internet connection, and the existing tunnel profile. Replace credentials if needed.')
                if time.monotonic() > deadline:
                    raise RuntimeError('The tunnel did not become ready within 45 seconds. Check internet access, '
                                       'key permissions, and the existing profile. A pre-existing tunnel was left running.')
                time.sleep(.5)
        except BaseException:
            if supervisor_started:
                record = request_stop('tunnel')
                if record:
                    wait_stopped(record)
                elif child.poll() is None:
                    # Supervisor publishes state before it can start a tunnel. Give it
                    # time to publish, then stop by token; never abandon a starting tree.
                    deadline = time.monotonic() + 5
                    while child.poll() is None and time.monotonic() < deadline:
                        record = request_stop('tunnel')
                        if record:
                            wait_stopped(record)
                            break
                        time.sleep(.1)
                    if child.poll() is None:
                        child.terminate()  # exact newly created supervisor; Job Object cleans its tree
                        child.wait(timeout=5)
            if worker_started:
                record = request_stop('worker')
                if record:
                    wait_stopped(record)
            raise


def stop():
    with OperationLock():
        # Stop the incoming tunnel first, then cooperatively stop at a simulation checkpoint.
        found, unknown = tunnels()
        tunnel_record = read_json(root() / 'tunnel-runtime.json')
        if found and (not valid(tunnel_record) or
                      any(p['pid'] != tunnel_record.get('tunnel_pid') for p in found)):
            raise RuntimeError('This tunnel was started manually before the launcher. In its original PowerShell '
                               'window press Ctrl+C once, then use Stop again. The launcher will not force-stop an unowned tunnel.')
        if unknown:
            raise RuntimeError('Windows cannot identify existing tunnel processes safely. Close only the Combat Lab '
                               'tunnel in its original window, then retry.')
        record = request_stop('tunnel')
        if record:
            wait_stopped(record)
        record = request_stop('worker')
        if record:
            wait_stopped(record)
        elif database_status()['online']:
            raise RuntimeError('The worker predates launcher shutdown support. Press Ctrl+C in its original '
                               'PowerShell window once. Future launcher starts support the Stop shortcut.')
        return status()


def supervise():
    """Dedicated console and kill-on-close Job Object, containing only this tunnel tree."""
    job_handle = win.child_job()
    token = uuid.uuid4().hex
    state_path = root() / 'tunnel-runtime.json'
    record = dict(pid=os.getpid(), created=win.identity(os.getpid()), token=token)
    write_json(state_path, record)
    child = None
    try:
        key = win.protect((root() / 'runtime-key.dpapi').read_bytes(), decrypt=True).decode('utf-8')
        env = dict(os.environ)
        env['CONTROL_PLANE_API_KEY'] = key
        # Never capture tunnel output: credentials and raw HTTP cannot enter launcher logs.
        child = subprocess.Popen([str(TUNNEL), 'run', '--profile-file', str(CONFIG),
                                  '--health.listen-addr', '127.0.0.1:0',
                                  '--allow-remote-ui=false', '--open-web-ui=false',
                                  '--log.http-raw-unsafe=false', '--tracing.enabled=false',
                                  '--log.file', 'stdout'], cwd=PROJECT, env=env,
                                 stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                 stderr=subprocess.DEVNULL,
                                 creationflags=subprocess.CREATE_NEW_PROCESS_GROUP)
        del key, env
        record['tunnel_pid'] = child.pid
        write_json(state_path, record)
        while child.poll() is None:
            if read_json(root() / 'tunnel-stop.json').get('token') == token:
                win.interrupt_group(child.pid)
                try:
                    child.wait(timeout=15)
                except subprocess.TimeoutExpired:
                    # Exiting this supervisor closes its Job Object and only this owned tree.
                    pass
                return
            time.sleep(.2)
        write_json(root() / 'tunnel-error.json', {'error': 'Tunnel exited; check connection and credential permissions.'})
    except BaseException:
        write_json(root() / 'tunnel-error.json', {'error': 'Tunnel startup failed; check paths and saved credential.'})
    finally:
        state_path.unlink(missing_ok=True)
        (root() / 'tunnel-stop.json').unlink(missing_ok=True)
        # Keep job_handle alive through interpreter exit; closing it kills this process too.


def gui(action):
    import tkinter as tk
    from tkinter import messagebox, simpledialog
    window = tk.Tk()
    window.title('Mystaria Combat Lab')
    window.geometry('720x470')
    window.minsize(650, 400)
    text = tk.Text(window, wrap='word', font=('Segoe UI', 11), padx=16, pady=16)
    text.pack(fill='both', expand=True)
    frame = tk.Frame(window)
    frame.pack(pady=12)
    busy = False
    buttons = []

    def display(message):
        text.config(state='normal')
        text.delete('1.0', 'end')
        text.insert('1.0', message)
        text.config(state='disabled')

    def credentials():
        key = simpledialog.askstring('Combat Lab runtime key',
                                     'Enter the existing runtime key (Tunnels Read + Use).\n'
                                     'Windows will encrypt it for your user account.',
                                     show='*', parent=window)
        if key is None:
            return False
        try:
            save_key(key)
            return True
        except Exception:
            messagebox.showerror('Credential storage failed',
                                 'Windows could not securely save the key. Your previous key is unchanged.', parent=window)
            return False
        finally:
            key = None

    def perform(which):
        nonlocal busy
        if busy:
            return
        if which == 'credentials':
            if credentials():
                perform('status')
            return
        if which == 'forget':
            if messagebox.askyesno('Remove saved key?', 'Remove only the encrypted local copy?\n'
                                   'This does not revoke your API key or stop a running tunnel.', parent=window):
                try:
                    (root() / 'runtime-key.dpapi').unlink(missing_ok=True)
                except OSError:
                    messagebox.showerror('Could not remove key', 'Windows denied access to the encrypted credential file.', parent=window)
            perform('status')
            return
        if which == 'start':
            try:
                validation()
                found, unknown = tunnels()
                if not found and not (root() / 'runtime-key.dpapi').exists() and not credentials():
                    display('Startup cancelled. Save the runtime key to enable one-click starts.')
                    return
            except Exception as error:
                display(str(error) if isinstance(error, RuntimeError) else 'Windows could not verify the installation paths.')
                return
        if which == 'stop':
            try:
                db = database_status()
            except Exception:
                display('Cannot read experiment status. No services were stopped.')
                return
            if not messagebox.askyesno('Stop Mystaria Combat Lab?',
                    f"{db['running']} running; {db['queued']} queued experiments.\n\n"
                    'Running experiments will stop at a checkpoint and be marked failed; rerun with a new UUID.\n'
                    'Queued jobs wait for the next start. Saved results remain available.\n'
                    'ChatGPT cannot reach Combat Lab while its tunnel is stopped.\n\nStop now?', parent=window):
                return
        busy = True
        for button in buttons:
            button.config(state='disabled')
        display({'start': 'Starting and checking services (up to about a minute)…',
                 'stop': 'Stopping only Combat Lab services…', 'status': 'Checking services…'}[which])

        def task():
            try:
                value = {'start': start, 'stop': stop, 'status': status}[which]()
                prefix = ('Combat Lab is ready. Open ChatGPT and use the existing Mystaria Combat Lab plugin.\n\n'
                          if which == 'start' else 'Combat Lab services stopped.\n\n' if which == 'stop' else '')
                message = prefix + describe(value)
            except Exception as error:
                message = ('Could not complete this operation.\n\n' + str(error) if isinstance(error, RuntimeError)
                           else 'Windows could not access a required file, process, or database. Check installation paths '
                           'and run under the same Windows account as your worker. No saved experiments were deleted.')
            def done():
                nonlocal busy
                display(message)
                busy = False
                for button in buttons:
                    button.config(state='normal')
            window.after(0, done)
        threading.Thread(target=task, daemon=True).start()

    for label, which in [('Start', 'start'), ('Stop', 'stop'), ('Check status', 'status'),
                         ('Replace credentials', 'credentials'), ('Remove saved key', 'forget')]:
        button = tk.Button(frame, text=label, command=lambda value=which: perform(value))
        button.pack(side='left', padx=4)
        buttons.append(button)
    window.protocol('WM_DELETE_WINDOW', lambda: messagebox.showinfo('Please wait', 'Let the current operation finish first.')
                    if busy else window.destroy())
    window.after(100, lambda: perform(action))
    window.mainloop()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', nargs='?', choices=['start', 'stop', 'status', 'credentials', 'forget'], default='start')
    parser.add_argument('--supervise-tunnel', action='store_true', help=argparse.SUPPRESS)
    parser.add_argument('--console', action='store_true', help='Print status; start/stop without GUI (stop requires --confirm-stop)')
    parser.add_argument('--confirm-stop', action='store_true')
    args = parser.parse_args()
    if args.supervise_tunnel:
        supervise()
    elif args.console:
        if args.action not in ('start', 'stop', 'status'):
            parser.error('Use the desktop window for masked credential management.')
        if args.action == 'stop' and not args.confirm_stop:
            parser.error('Stopping fails running experiments; queued jobs and saved results remain. Add --confirm-stop to proceed.')
        try:
            result = {'start': start, 'stop': stop, 'status': status}[args.action]()
            print(json.dumps(result, indent=2))
            return 0 if args.action != 'start' or result['mcp_expected'] else 1
        except Exception as error:
            print(str(error) if isinstance(error, RuntimeError) else 'Windows could not complete the operation. Check paths and permissions.', file=sys.stderr)
            return 1
    else:
        gui(args.action)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
