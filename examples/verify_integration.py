"""Check the saved API workflow in a disposable database."""
from datetime import datetime,timezone,timedelta
from tempfile import TemporaryDirectory
from fastapi.testclient import TestClient
from queuelens.api import create_app

def main():
    with TemporaryDirectory() as folder:
        with TestClient(create_app(folder+"/verify.sqlite3",api_token="")) as client:
            timestamp="2026-01-01T00:00:00Z"
            for index in range(20):
                body=dict(model_version="verify",event_id=str(index),event_time=timestamp,
                          probability=.1 if index<10 else .9)
                assert client.post("/v1/predictions",json=body).status_code==201
                assert client.post("/v1/predictions",json=body).status_code==200
            block=dict(model_version="verify",block_id="batch",event_ids=[str(i) for i in range(20)],
                       request_time=timestamp,budget=8,policy="adaptive",history_weight=.5)
            response=client.post("/v1/blocks",json=block)
            assert response.status_code==200,response.text
            assert client.post("/v1/blocks",json=block).json()==response.json()
            assert client.post("/v1/blocks",json=dict(block,history_weight=1)).status_code==409
            url="/v1/blocks/verify/batch/decision"
            assert client.get(url,params=dict(as_of=timestamp)).json()["risk"]["pending"]==8
            for selection in response.json()["selections"]:
                label=int(int(selection["event_id"])<10)
                assert client.post("/v1/labels",json=dict(model_version="verify",
                    event_id=selection["event_id"],arrival_time="2026-01-01T01:00:00Z",label=label)).status_code==201
            assert client.get(url,params=dict(as_of="2026-01-01T01:00:00Z")).json()["risk"]["pending"]==0
            assert client.get(url,params=dict(as_of=timestamp)).json()["risk"]["pending"]==8
            future=(datetime.now(timezone.utc)+timedelta(days=1)).isoformat()
            assert client.post("/v1/predictions",json=dict(model_version="new-model",event_id="new",event_time=timestamp,probability=.1)).status_code==201
            assert client.post("/v1/blocks",json=dict(model_version="new-model",block_id="future-batch",event_ids=["new"],request_time=timestamp,budget=1)).status_code==200
            plan=dict(plan_id="verify-plan",model_version="new-model",
                      checks=[dict(as_of=future,block_ids=["future-batch"])])
            assert client.post("/v1/plans",json=plan).status_code==200
            assert client.get("/v1/plans/verify-plan").json()["checks"][0]["state"]=="scheduled"
            assert client.get("/").status_code==200
    print("Integration checks passed. Temporary database removed.")

if __name__=="__main__":
    main()
