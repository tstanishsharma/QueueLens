"""Create a source ZIP excluding runtime databases, secrets and linked files."""
import argparse
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED

EXCLUDED={'.git','.venv','__pycache__','local-data','build','dist','node_modules'}

def releasable(path,root):
    relative=path.relative_to(root)
    if not path.is_file() or path.is_symlink():
        return False
    if not path.resolve().is_relative_to(root.resolve()):
        return False
    if any(p in EXCLUDED or p.endswith('.egg-info') for p in relative.parts):
        return False
    if path.name.startswith('.env') or path.suffix.lower() in ('.pem','.key','.db','.db3','.sqlite','.sqlite3','.tsbuildinfo'):
        return False
    if path.name.endswith(('-wal','-shm','-journal')):
        return False
    if relative.parts[0]=='runs' and 'workspace' in relative.parts:
        return False
    # --database permits extensionless names; inspect the SQLite file signature.
    with path.open('rb') as stream:
        if stream.read(16)==b'SQLite format 3\x00':
            return False
    return True

def package(root,target):
    if target.resolve().is_relative_to(root.resolve()):
        raise ValueError('Save the release outside its source tree')
    with ZipFile(target,'w',ZIP_DEFLATED) as archive:
        for path in sorted(root.rglob('*')):
            if releasable(path,root):
                archive.write(path,path.relative_to(root).as_posix())
        if archive.testzip() is not None:
            raise RuntimeError('Release archive failed integrity check')
        count=len(archive.namelist())
    target.with_suffix('.zip.sha256').write_text(sha256(target.read_bytes()).hexdigest()+'  '+target.name+'\n')
    print(f'Packaged {count} files into {target}')

def main():
    root=Path(__file__).resolve().parents[1]
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=root.parent/'QueueLens.zip')
    args=parser.parse_args()
    package(root,args.output)

if __name__=='__main__':main()
