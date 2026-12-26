"""PCB Suite. Public V4. Offline by default. Only --with-jlc-cli downloads extra files."""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import sys
import tempfile
import zipfile

GOLD = '0a1d66223f076f29053d1e4ba74806e4691912b194a873eedae2477fe571a1ed'

def sha(b):
    return hashlib.sha256(b).hexdigest()


def validate_path(key):
    p = PurePosixPath(key)
    if (not key or p.is_absolute() or p.as_posix() != key or '..' in p.parts
            or ':' in key or '\\' in key or any(s.endswith((' ', '.')) for s in p.parts)):
        raise ValueError('Unsafe path ' + repr(key))
    return key


def unpack(raw):
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        files = {}
        seen = set()
        if sum(x.file_size for x in z.infolist()) > 64000000:
            raise ValueError('Unexpectedly large backup')
        for item in z.infolist():
            if item.is_dir():
                continue
            key = validate_path(item.filename)
            if key.casefold() in seen or (item.external_attr >> 16) & 0o170000 == 0o120000:
                raise ValueError('Duplicate path or symlink ' + key)
            seen.add(key.casefold())
            files[key] = z.read(item)
    return files


def validate(files):
    checks = {}
    for line in files['SHA256SUMS.txt'].decode('utf8').splitlines():
        expected, name = line.split('  ', 1)
        if name in checks:
            raise ValueError('Duplicate checksum')
        checks[validate_path(name)] = expected
    if set(files) != set(checks) | {'SHA256SUMS.txt'}:
        raise ValueError('Unexpected or missing files')
    for name, expected in checks.items():
        if sha(files[name]) != expected:
            raise ValueError('Checksum mismatch ' + name)



def download_cli():
    """Read only four pinned files. Do not extract or execute upstream scripts."""
    import urllib.request
    commit = '3f506859660c2749620db336941ffb276c8dcacc'
    checks = {
        "README.md": "6acb62ac6157b3a355eed780b5c8345da6a9ea497013b08c32b0286261f11762",
        "SKILL.md": "df7ed71b24acbf6cc9f45a71582e38d82654269a17d28bccabf99b2560422dfe",
        "agents/openai.yaml": "7af4d6e98a341cfa9f4354df00ec80a0edc13bae64499fb80470bfa03c0221d5",
        "scripts/check.ps1": "f930af3cc7feaa4bd3b31fbe711131d73d51765ea8d76ecf90349a949295072e"
}
    url = 'https://codeload.github.com/Annmlo/JLC_CLI_SKILL/zip/' + commit
    request = urllib.request.Request(url, headers={'User-Agent': 'codex-pcb-toolkit/4'})
    with urllib.request.urlopen(request, timeout=25) as response:
        if response.url != url:
            raise ValueError('Unexpected download location')
        data = response.read(1024 * 1024 + 1)
    if len(data) > 1024 * 1024:
        raise ValueError('Unexpected CLI archive size')
    prefix = 'JLC_CLI_SKILL-' + commit + '/'
    files = unpack(data)
    if set(files) != {prefix + path for path in checks}:
        raise ValueError('Unexpected CLI file list')
    result = {}
    for path, expected in checks.items():
        raw = files[prefix + path]
        if sha(raw) != expected:
            raise ValueError('CLI checksum mismatch: ' + path)
        result[path] = raw
    return result


def payload(with_cli=False):
    tool = Path(sys.argv[0]).resolve()
    if tool.name == 'installer.py':
        tool = tool.with_name('pcb-toolkit-v4.zip')
        if not tool.is_file():
            raise FileNotFoundError('Place pcb-toolkit-v4.zip next to installer.py')
    if zipfile.is_zipfile(tool):
        files = unpack(tool.read_bytes())
    else:
        root = Path(__file__).resolve().parent
        sums = (root / 'SHA256SUMS.txt').read_bytes()
        files = {'SHA256SUMS.txt': sums}
        for line in sums.decode('utf8').splitlines():
            name = validate_path(line.split('  ', 1)[1])
            files[name] = (root / name).read_bytes()
    validate(files)
    if sha(files['skills-v4.zip']) != GOLD:
        raise ValueError('Unexpected V4 payload')
    archive=unpack(files['skills-v4.zip'])
    validate(archive)
    rows=json.loads(archive['manifest.json'])
    targets={}
    for name in rows['directories']:
        if '/' in validate_path(name) or name.startswith('.'):
            raise ValueError('Invalid directory')
        prefix='skills/'+name+'/'
        items={k[len(prefix):]:b for k,b in archive.items() if k.startswith(prefix)}
        if 'SKILL.md' not in items:raise ValueError('Missing skill entry '+name)
        targets['skills/'+name]=items
    if len(targets)!=29 or 'skills/pcb-suite' not in targets:
        raise ValueError('Missing skill folders')
    if with_cli:
        targets['skills/jlc-cli-skill'] = download_cli()
    for n in ['SKILL_INDEX.json', 'SKILL_INDEX.md', '执行约定.md', '原理图统一执行.md', '原理图画法硬要求.md']:
        targets['skills/'+n]=archive['skills/'+n]
    return targets, rows['upgrade_from'], [archive['preflight-v1.md'],archive['preflight-v3.md']], archive['preflight.md']


def fingerprint(data):
    if data is None:return None
    if isinstance(data,bytes):return sha(data)
    return sha(json.dumps({k:sha(b) for k,b in data.items()},sort_keys=True,separators=(',',':')).encode())


def readback(p):
    if p.is_symlink() or p.resolve()!=p:raise ValueError('Refusing indirect target '+str(p))
    if not p.exists():return None
    if p.is_file():return p.read_bytes()
    data={}
    for f in p.rglob('*'):
        if f.is_symlink() or not f.resolve().is_relative_to(p):raise ValueError('Linked file under '+str(p))
        if f.is_file() and '__pycache__' not in f.relative_to(p).parts and f.suffix!='.pyc':
            data[f.relative_to(p).as_posix()]=f.read_bytes()
    return data


def plan(home,targets,old,block1,block2,remove):
    actions={}
    keep=[]
    if not remove:
        for key,src in targets.items():
            now=fingerprint(readback(home/key))
            if now==fingerprint(src):continue
            if now is None or (key in old and now in old[key]):
                actions[key]=(now,src)
            else:keep.append(key)
        legacy='skills/low-speed-interface'
        prior=fingerprint(readback(home/legacy))
        if prior is not None:
            if prior in old[legacy] and 'skills/peripheral-interface' not in keep:
                actions[legacy]=(prior,None)
            else:
                keep.append(legacy)
        if 'skills/pcb-suite' in keep:
            raise ValueError('Custom entry preserved. Merge pcb-suite manually before upgrading.')
    existing=readback(home/'AGENTS.md')
    raw=existing or b''
    raw.decode('utf-8-sig')
    previous=[b'\n\n'+b.strip()+b'\n' for b in block1]
    prev=next((b for b in previous if raw.count(b)==1),None)
    nextblock=b'\n\n'+block2.strip()+b'\n'
    if raw.count(nextblock)==1:
        new=raw.replace(nextblock,b'') if remove else raw
    elif prev is not None:
        new=raw.replace(prev,b'' if remove else nextblock)
    elif b'<!-- pcb-suite:preflight:' in raw:
        raise ValueError('Custom global block preserved. No changes made.')
    else:
        new=raw if remove else raw+nextblock
    if new.count(b'<!-- pcb-suite:preflight:')>1:raise ValueError('Duplicate preflight rules')
    if raw!=new:actions['AGENTS.md']=(fingerprint(existing),new)
    return actions,keep


def place(p,data):
    if isinstance(data,dict):
        for k,b in data.items():place(p/validate_path(k),b)
    else:
        p.parent.mkdir(parents=True,exist_ok=True)
        with p.open('xb') as f:f.write(data)


def switch(home,actions):
    home.mkdir(parents=True,exist_ok=True)
    backup=home/'pcb-suite-backups'
    if backup.resolve()!=backup or (home/'skills').resolve()!=home/'skills':
        raise ValueError('Indirect destination')
    backup.mkdir(exist_ok=True)
    job=Path(tempfile.mkdtemp(prefix='v4-',dir=backup)).resolve()
    if job.parent!=backup:raise ValueError('Invalid backup')
    def move(a,b):
        if not (a.resolve()==a and b.resolve()==b and a.is_relative_to(home) and b.is_relative_to(home)):
            raise ValueError('Indirect path')
        if b.exists() or b.is_symlink():raise ValueError('Destination appeared during setup')
        b.parent.mkdir(parents=True,exist_ok=True)
        a.rename(b)
    for key,(old,data) in actions.items():
        if data is None:continue
        target=job/'staged'/key
        place(target,data)
        if fingerprint(readback(target))!=fingerprint(data):raise ValueError('Staging mismatch')
    journal=[]
    log={k:{'prior':a,'new':fingerprint(b)} for k,(a,b) in actions.items()}
    (job/'changes.json').write_text(json.dumps(log,indent=2,ensure_ascii=False),'utf8')
    try:
        for key,(old,data) in actions.items():
            p=home/key
            if fingerprint(readback(p))!=old:raise ValueError('Local change during update '+key)
            if old is not None:
                move(p,job/'original'/key)
                journal.append((job/'original'/key,p))
            if data is None:continue
            move(job/'staged'/key,p)
            journal.append((p,job/'staged'/key))
            if fingerprint(readback(p))!=fingerprint(data):raise ValueError('Readback mismatch '+key)
    except BaseException:
        for a,b in reversed(journal):move(a,b)
        raise
    print('Local backup',job)
    return job


def main():
    parser=argparse.ArgumentParser(description='Codex PCB Toolkit V4, offline by default')
    parser.add_argument('--home',type=Path,default=Path(os.environ.get('CODEX_HOME') or Path.home()/'.codex'))
    parser.add_argument('--verify',action='store_true')
    parser.add_argument('--dry-run',action='store_true')
    parser.add_argument('--remove-rule',action='store_true')
    parser.add_argument('--with-jlc-cli', action='store_true',
                        help='Download four hash-pinned files from Annmlo/JLC_CLI_SKILL on GitHub')
    args=parser.parse_args()
    if args.with_jlc_cli and args.remove_rule:
        parser.error('--remove-rule does not need --with-jlc-cli')
    home=args.home.expanduser().resolve()
    data=payload(args.with_jlc_cli)
    print('V4 package verified with SHA-256')
    if args.verify:return
    actions,keep=plan(home,*data,args.remove_rule)
    print(len(actions),'targets',', '.join(actions))
    if keep:print('Different user files preserved',', '.join(keep))
    if args.dry_run:return
    if actions:switch(home,actions)
    print('No existing custom skill replaced. Open a new chat to use $pcb-suite.')


if __name__=='__main__':main()
