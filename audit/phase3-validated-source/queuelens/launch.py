"""Start the local API and scheduled-check worker together."""
import argparse
import os
import signal
import subprocess
import sys
import time

def run_services(commands):
    children = []
    def stop(signum, frame):
        raise KeyboardInterrupt
    previous = signal.signal(signal.SIGTERM,stop)
    previous_break = signal.signal(signal.SIGBREAK,stop) if hasattr(signal,"SIGBREAK") else None
    try:
        for command in commands:
            children.append(subprocess.Popen(command))
        while True:
            for child in children:
                code = child.poll()
                if code is not None:
                    print(f"QueueLens component exited with code {code}",file=sys.stderr)
                    return code if code else 1
            time.sleep(.25)
    except KeyboardInterrupt:
        return 0
    finally:
        signal.signal(signal.SIGTERM,previous)
        if previous_break is not None:
            signal.signal(signal.SIGBREAK,previous_break)
        for child in children:
            if child.poll() is None:
                child.terminate()
        for child in children:
            try:
                child.wait(timeout=5)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait()

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host",default="127.0.0.1")
    parser.add_argument("--port",type=int,default=8000)
    parser.add_argument("--database",default=os.environ.get("QUEUELENS_DB","queuelens.sqlite3"))
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("port must be between 1 and 65535")
    os.environ["QUEUELENS_DB"] = os.path.abspath(args.database)
    return run_services([
        [sys.executable,"-m","uvicorn","queuelens.api:app","--host",args.host,"--port",str(args.port)],
        [sys.executable,"-m","queuelens.worker","--database",os.environ["QUEUELENS_DB"]]
    ])

if __name__ == "__main__":
    raise SystemExit(main())
