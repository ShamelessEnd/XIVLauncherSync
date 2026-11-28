import os
import time
import XIVSecrets
from LogUtils import print_with_timestamp

def cleanup_xiv_pid_sock(pid):
    print_with_timestamp(f"cleaning up xiv socket files for pid {pid}")
    PID_PREFIX = f"sns.{pid}."
    for entry in os.scandir(XIVSecrets.LUA_SOCKET_FOLDER):
        if entry.name.startswith(PID_PREFIX) and entry.name.endswith(".sock") and entry.is_file():
            deregister_xiv_sock(entry.name[len("sns."):-len(".sock")])
            try:
                os.remove(entry.path)
            except FileNotFoundError:
                pass
            except Exception:
                print_with_timestamp(f"failed to remove socket {entry.path} for pid {pid}")

def full_cleanup_xiv_sockets():
    print_with_timestamp("cleaning up all xiv socket files")
    for entry in os.scandir(XIVSecrets.LUA_SOCKET_FOLDER):
        if entry.name.startswith("sns.") and entry.name.endswith(".sock") and entry.is_file():
            try:
                os.remove(entry.path)
            except FileNotFoundError:
                pass
            except Exception:
                print_with_timestamp(f"failed to remove socket {entry.path}")
    for path in (XIVSecrets.LUA_SOCKET_PID_INDEX, XIVSecrets.LUA_SOCKET_SOCK_INDEX):
        try:
            os.remove(path)
        except FileNotFoundError:
            pass
        except Exception:
            print_with_timestamp(f"failed to remove index {path}")

def _append_index(path, op, id):
    with open(path, "a", encoding="utf-8") as f:
        return f.write(f"{op}{id}@{int(time.time())}\n")

def register_xiv_sock(id):
    return _append_index(XIVSecrets.LUA_SOCKET_SOCK_INDEX, "+", id)

def deregister_xiv_sock(id):
    return _append_index(XIVSecrets.LUA_SOCKET_SOCK_INDEX, "-", id)

def register_xiv_pid(pid):
    return _append_index(XIVSecrets.LUA_SOCKET_PID_INDEX, "+", pid)

def deregister_xiv_pid(pid):
    return _append_index(XIVSecrets.LUA_SOCKET_PID_INDEX, "-", pid)

def send_xiv_shutdown(pid):
    if register_xiv_sock(pid):
        path = os.path.join(XIVSecrets.LUA_SOCKET_FOLDER, f"sns.{pid}.sock")
        with open(path, "a", encoding="utf-8") as f:
            return f.write(f"{int(time.time())}#EXIT#{pid}\n")
    else:
        print_with_timestamp(f"failed to create socket for sending shutdown to {pid}")
        return 0
