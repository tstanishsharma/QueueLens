"""Live local server/worker verification with an isolated database."""
from datetime import datetime,timezone,timedelta
import json
import os
from pathlib import Path
import socket
import signal
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
from urllib.request import Request,urlopen

def main():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1",0))
        port=sock.getsockname()[1]
    base=f"http://127.0.0.1:{port}"
    def request(route,body=None):
        data=None if body is None else json.dumps(body).encode()
        headers={"Content-Type":"application/json"}
        if os.environ.get("QUEUELENS_API_TOKEN"):
            headers["Authorization"]="Bearer "+os.environ["QUEUELENS_API_TOKEN"]
        with urlopen(Request(base+route,data=data,headers=headers),timeout=5) as response:
            return json.load(response)
    with TemporaryDirectory() as folder:
        environment=os.environ.copy()
        environment["PYTHONPATH"]=str(Path(__file__).resolve().parents[1]/"src")
        process=subprocess.Popen([sys.executable,"-m","queuelens.launch","--port",str(port),
                                  "--database",folder+"/db"],env=environment,
                                  stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
                                  creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if os.name=="nt" else 0)
        try:
            deadline=time.monotonic()+15
            while True:
                try:
                    request("/health")
                    break
                except OSError:
                    if process.poll() is not None or time.monotonic()>deadline:
                        raise RuntimeError("Local application did not start")
                    time.sleep(.1)
            start=datetime.now(timezone.utc)
            cutoff=(start+timedelta(seconds=5)).isoformat()
            for i in range(10):
                request("/v1/predictions",dict(model_version="v",event_id=str(i),
                    event_time=start.isoformat(),probability=.1))
            draw=request("/v1/blocks",dict(model_version="v",block_id="b",event_ids=[str(i) for i in range(10)],
                         request_time=start.isoformat(),budget=10))
            request("/v1/plans",dict(plan_id="live",model_version="v",
                checks=[dict(as_of=cutoff,block_ids=["b"])]))
            for audit in draw["selections"]:
                request("/v1/labels",dict(model_version="v",event_id=audit["event_id"],
                                         arrival_time=start.isoformat(),label=1))
            deadline=time.monotonic()+20
            while True:
                status=request("/v1/plans/live")
                if status["checks"][0]["state"]=="completed":
                    break
                if time.monotonic()>deadline:
                    raise RuntimeError("Scheduled worker did not complete the check")
                time.sleep(.25)
            assert status["checks"][0]["result"]["decision"]["status"]=="alert"
            report=request("/v1/plans/live/report")
            assert report["plan"]["checks"][0]["result"]==status["checks"][0]["result"]
            print("Live API, scheduled worker, saved decision and report passed")
        finally:
            if os.name=="nt":
                process.send_signal(signal.CTRL_BREAK_EVENT)
            else:
                process.terminate()
            process.wait(timeout=15)

if __name__=="__main__":
    main()
