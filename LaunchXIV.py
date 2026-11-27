from LogUtils import print_with_timestamp
from filelock import FileLock, Timeout
import SendXIVOTP
import subprocess
import sys
import time
from XIVProcess import get_running_xiv_pids, is_xiv_pid_running, is_launcher_running, kill_launcher, kill_xiv_pid
from XIVLuaSocket import register_xiv_pid, deregister_xiv_pid, cleanup_xiv_pid_sock, force_cleanup_xiv_sockets, send_xiv_shutdown
import XIVSecrets

XIV_LAUNCH_LOCK_TIMEOUT = 660

def _cleanup_closed_xiv_pid(pid):
    if pid:
        deregister_xiv_pid(pid)
        cleanup_xiv_pid_sock(pid)
    if not get_running_xiv_pids():
        force_cleanup_xiv_sockets()

def pre_launch_xiv_cleanup():
    lock = FileLock(XIVSecrets.XIV_LAUNCH_LOCK_FILE)
    try:
        with lock.acquire(timeout=XIV_LAUNCH_LOCK_TIMEOUT):
            if not get_running_xiv_pids():
                force_cleanup_xiv_sockets()
    except Timeout:
        print_with_timestamp("failed to acquire launch lock for pre-launch cleanup")

def on_exit_xiv_cleanup(pid):
    lock = FileLock(XIVSecrets.XIV_LAUNCH_LOCK_FILE)
    try:
        with lock.acquire(timeout=XIV_LAUNCH_LOCK_TIMEOUT):
            _cleanup_closed_xiv_pid(pid)
    except Timeout:
        print_with_timestamp("failed to acquire launch lock for cleaning up exited xiv")

def graceful_exit_xiv(pid):
    print_with_timestamp(f"exit requested for pid {pid}")
    lock = FileLock(XIVSecrets.XIV_LAUNCH_LOCK_FILE)
    try:
        with lock.acquire(timeout=XIV_LAUNCH_LOCK_TIMEOUT):
            try:
                if not is_xiv_pid_running(pid):
                    return True
                send_xiv_shutdown(pid)
                timeout = 600
                while is_xiv_pid_running(pid) and timeout > 0:
                    time.sleep(1)
                    timeout -= 1
                if is_xiv_pid_running(pid):
                    print_with_timestamp(f"failed to gracefully exit pid {pid}, terminating")
                    return kill_xiv_pid(pid)
                else:
                    print_with_timestamp(f"closed pid {pid}")
                    return True
            finally:
                _cleanup_closed_xiv_pid(pid)
    except Timeout:
        print_with_timestamp("failed to acquire launch lock for exiting xiv")
        return False

def force_exit_xiv(pid):
    print_with_timestamp(f"force exit requested for pid {pid}")
    lock = FileLock(XIVSecrets.XIV_LAUNCH_LOCK_FILE)
    try:
        with lock.acquire(timeout=XIV_LAUNCH_LOCK_TIMEOUT):
            try:
                return kill_xiv_pid(pid)
            finally:
                _cleanup_closed_xiv_pid(pid)
    except Timeout:
        print_with_timestamp("failed to acquire launch lock for terminating xiv")
        return False

def _launch_xiv(index, otp_timeout, launch_timeout, auto_login):
    print_with_timestamp(f"launching xiv {index}")
    if not kill_launcher():
        return 0
    current_pids = set(get_running_xiv_pids())
    subprocess.call(XIVSecrets.XIV_LAUNCH_COMMANDS[index], shell=True, cwd='C:\\')
    if not auto_login:
        return 0
    if not SendXIVOTP.send_xiv_otp(XIVSecrets.XIV_OTP_SECRETS[index], otp_timeout):
        print_with_timestamp("failed to send OTP")
        kill_launcher()
        return 0
    print_with_timestamp("waiting for xiv to launch")
    xiv_pid = 0
    while not xiv_pid and is_launcher_running() and launch_timeout > 0:
        time.sleep(1)
        launch_timeout -= 1
        new_pids = set(get_running_xiv_pids())
        if new_pids - current_pids:
            xiv_pid = list(new_pids - current_pids)[0]
    if xiv_pid and is_xiv_pid_running(xiv_pid):
        print_with_timestamp("xiv launched: " + str(xiv_pid))
        return xiv_pid
    else:
        print_with_timestamp("failed to launch xiv")
        kill_launcher()
        return 0

def launch_xiv_with_lock(index, auto_login=True):
    lock = FileLock(XIVSecrets.XIV_LAUNCH_LOCK_FILE)
    try:
        with lock.acquire(timeout=XIV_LAUNCH_LOCK_TIMEOUT):
            pid = _launch_xiv(index, 60, 300, auto_login)
            if pid:
                register_xiv_pid(pid)
            return pid
    except Timeout:
        print_with_timestamp("failed to acquire lock for launching xiv")
        return 0

if __name__ == '__main__':
    launch_xiv_with_lock(int(sys.argv[1]), len(sys.argv) < 3 or sys.argv[2].lower() != "false")
