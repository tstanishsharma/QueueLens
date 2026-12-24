"""Snapshot current source and result hashes, or verify a previous snapshot."""
import argparse
from datetime import datetime,timezone
from hashlib import sha256
from importlib.metadata import version,PackageNotFoundError
import json
from pathlib import Path
import platform

ROOT=Path(__file__).resolve().parents[1]
DESTINATION=ROOT/"experiments"/"manifest.json"

def digest(path):
    with path.open("rb") as stream:
        value=sha256()
        for chunk in iter(lambda:stream.read(1024*1024),b""):
            value.update(chunk)
    return value.hexdigest()

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify",action="store_true")
    parser.add_argument("--dataset",type=Path,help="Optional local dataset to fingerprint")
    args=parser.parse_args()
    if args.verify:
        manifest=json.loads(DESTINATION.read_text())
        mismatches=[name for name,expected in manifest["files"].items()
                    if not (ROOT/name).is_file() or digest(ROOT/name)!=expected]
        if mismatches:
            raise SystemExit("Changed or missing files: "+", ".join(mismatches))
        print("Verified",len(manifest["files"]),"source and result files")
        return
    files={}
    for folder in ("src","examples","experiments"):
        for path in sorted((ROOT/folder).rglob("*")):
            if path==DESTINATION or "__pycache__" in path.parts:
                continue
            if path.is_file() and path.suffix in (".py",".csv",".json",".html"):
                files[path.relative_to(ROOT).as_posix()]=digest(path)
    packages={}
    for name in ("river","numpy","scipy","fastapi","pydantic","uvicorn"):
        try:packages[name]=version(name)
        except PackageNotFoundError:packages[name]=None
    dataset=None
    if args.dataset:
        dataset=dict(filename=args.dataset.name,sha256=digest(args.dataset))
    manifest=dict(schema=1,created_at=datetime.now(timezone.utc).isoformat(),
                  provenance="Retrospective snapshot of current artifacts; original run environments were not captured.",
                  python=platform.python_version(),platform=platform.platform(),
                  packages=packages,dataset=dataset,files=files)
    DESTINATION.write_text(json.dumps(manifest,indent=2))
    print("Saved",len(files),"file hashes")

if __name__=="__main__":
    main()
