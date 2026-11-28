import time
import signal
import sys
import LaunchXIV
import XIVProcess
import SyncSNDScripts
import SyncXIVLauncher
from LogUtils import print_with_timestamp

def auto_retainer_loop(instance):
    pid = 0
    base_handler = signal.getsignal(signal.SIGINT)
    def force_handler(sig, frame):
        signal.signal(signal.SIGINT, base_handler)
        if pid:
            LaunchXIV.force_exit_xiv(pid)
        sys.exit(0)
    def grace_handler(sig, frame):
        signal.signal(signal.SIGINT, force_handler)
        if pid:
            if not LaunchXIV.graceful_exit_xiv(pid):
                signal.signal(signal.SIGINT, base_handler)
                LaunchXIV.force_exit_xiv(pid)
        else:
            LaunchXIV.force_exit_launcher()
        sys.exit(0)
    signal.signal(signal.SIGINT, grace_handler)
    SyncSNDScripts.sync_sndscripts()
    SyncXIVLauncher.sync_xivlauncher(str(instance))
    LaunchXIV.pre_launch_xiv_cleanup()
    SLEEP_TIME = 10
    xiv_uptime = 0
    while True:
        if not pid or not XIVProcess.is_xiv_pid_running(pid):
            print_with_timestamp("xiv not running - launching")
            if pid:
                LaunchXIV.on_exit_xiv_cleanup(pid)
                pid = 0
            xiv_uptime = 0
            pid = LaunchXIV.launch_xiv_with_lock(instance)
        else:
            xiv_uptime += SLEEP_TIME
            if xiv_uptime > 203600:
                print_with_timestamp("xiv failed to restart - killing xiv")
                if LaunchXIV.force_exit_xiv(pid):
                    xiv_uptime = 0
                    pid = 0
        time.sleep(SLEEP_TIME)

if __name__ == '__main__':
    auto_retainer_loop(int(sys.argv[1]) if len(sys.argv) > 1 else 3)
