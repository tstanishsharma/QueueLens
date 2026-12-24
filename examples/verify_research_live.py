"""Exercise real HTTP, automatic research issuance and immutable replay."""
from datetime import datetime,timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import Request,urlopen
import json,os,socket,subprocess,sys,time

root=Path(__file__).resolve().parents[1]
def main():
    with TemporaryDirectory() as folder:
        with socket.socket() as s:s.bind(('127.0.0.1',0));port=s.getsockname()[1]
        base=f'http://127.0.0.1:{port}'
        env=dict(os.environ,PYTHONPATH=str(root/'src'))
        def request(route,body=None):
            headers={'Content-Type':'application/json'}
            if env.get('QUEUELENS_API_TOKEN'):headers['Authorization']='Bearer '+env['QUEUELENS_API_TOKEN']
            with urlopen(Request(base+route,data=None if body is None else json.dumps(body).encode(),headers=headers),timeout=5) as r:return json.load(r)
        process=subprocess.Popen([sys.executable,'-m','queuelens.launch','--port',str(port),'--database',folder+'/db'],env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        try:
            deadline=time.monotonic()+20
            while True:
                try:request('/health');break
                except OSError:
                    if time.monotonic()>deadline:raise RuntimeError('Research application failed to start')
                    time.sleep(.1)
            request('/v1/research/protocols',dict(protocol_id='live',config=dict(review_budget=8,look_seconds=1,decision_allocation_enabled=False)))
            for i in range(8):request('/v1/predictions',dict(model_version='v',event_id=str(i),event_time=datetime.now(timezone.utc).isoformat(),probability=.1))
            request('/v1/research/protocols/live/cohorts',dict(cohort_id='c',model_version='v',event_ids=[str(i) for i in range(8)]))
            for i in range(8):request('/v1/labels',dict(model_version='v',event_id=str(i),arrival_time=datetime.now(timezone.utc).isoformat(),label=1))
            deadline=time.monotonic()+20
            while True:
                state=request('/v1/research/protocols/live');latest=state['cohorts'][0]['latest']
                if latest and latest['result']['status']=='alert':break
                if time.monotonic()>deadline:raise RuntimeError('Research worker failed to issue a census alert')
                time.sleep(.2)
            assert request('/v1/research/decisions/'+str(latest['sequence'])+'/replay')['reproduced']
            aggregate=request('/v1/research/windows',dict(cohorts=[dict(protocol_id='live',cohort_id='c')]))
            assert aggregate['result']['status']=='alert'
            assert request('/v1/research/decisions/'+str(aggregate['sequence'])+'/replay')['reproduced']
            print('Live research API, worker, single/aggregate decisions and replay passed')
        finally:process.terminate();process.wait(timeout=15)

if __name__=='__main__':main()
