"""Run one project benchmark and retain its execution record."""
import argparse
from datetime import datetime,timezone
from importlib.metadata import distributions
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
from uuid import uuid4
from manifest import ROOT,digest

def snapshot(root=ROOT):
    return {p.relative_to(root).as_posix():digest(p)
            for folder in ("src","experiments","examples")
            for p in sorted((root/folder).rglob("*.py"))
            if "__pycache__" not in p.parts}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    scripts=sorted(p.name for p in Path(__file__).parent.glob("*.py")
                   if p.name not in ("run_recorded.py","manifest.py"))
    parser.add_argument("script",choices=scripts)
    args=parser.parse_args()
    run_id=datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")+"-"+uuid4().hex[:8]
    directory=ROOT/"runs"/run_id
    directory.mkdir(parents=True)
    workspace=directory/"workspace"
    workspace.mkdir()
    for folder in ("src","experiments","examples"):
        shutil.copytree(ROOT/folder,workspace/folder,ignore=shutil.ignore_patterns("__pycache__"))
    command=[sys.executable,str(workspace/"experiments"/args.script)]
    environment=os.environ.copy()
    environment["PYTHONPATH"]=str(workspace/"src")+os.pathsep+environment.get("PYTHONPATH","")
    record=dict(run_id=run_id,status="running",command=command,
                started_at=datetime.now(timezone.utc).isoformat(),
                python=platform.python_version(),platform=platform.platform(),
                packages={d.metadata["Name"]:d.version for d in distributions()},
                source_before=snapshot(workspace))
    destination=directory/"run.json"
    destination.write_text(json.dumps(record,indent=2))
    before_outputs = {p.name:(digest(p),p.stat().st_mtime_ns)
                      for p in (workspace/"experiments").iterdir()
                      if p.is_file() and p.suffix in (".csv",".json")}
    code=1
    try:
        with (directory/"output.log").open("w") as log:
            process=subprocess.Popen(command,cwd=workspace,env=environment,stdout=log,stderr=subprocess.STDOUT)
            try:
                code=process.wait()
            except KeyboardInterrupt:
                process.terminate()
                try:process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill();process.wait()
                code=130
        record["status"]="succeeded" if code==0 else "failed"
        record["exit_code"]=code
    except OSError as error:
        record["status"]="failed"
        record["error"]=str(error)
    finally:
        record["finished_at"]=datetime.now(timezone.utc).isoformat()
        record["source_after"]=snapshot(workspace)
        record["source_changed"]=record["source_before"]!=record["source_after"]
        record["artifact_hashes"]={}
        record["captured_artifacts"]={}
        (directory/"artifacts").mkdir()
        for file in sorted((workspace/"experiments").iterdir()):
            if file.is_file() and file.suffix in (".csv",".json"):
                fingerprint = digest(file)
                record["artifact_hashes"][file.name]=fingerprint
                state = (fingerprint,file.stat().st_mtime_ns)
                if before_outputs.get(file.name) != state:
                    target=directory/"artifacts"/file.name
                    shutil.copyfile(file,target)
                    record["captured_artifacts"][file.name]=digest(target)
        destination.write_text(json.dumps(record,indent=2))
    print(directory)
    return code

if __name__=="__main__":
    raise SystemExit(main())
