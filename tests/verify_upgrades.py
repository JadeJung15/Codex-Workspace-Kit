"""Rebuild historical installers from Git and test Windows upgrades in isolation."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import textwrap

k = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(k))
import kit

release = kit.VERSION


def git(*args):
    return subprocess.check_output(["git", *args], cwd=k, timeout=60)


def snapshots(work):
    # Only run a historical installer if its content matches the release manifest.
    wanted = {digest: tag for tag, digest in kit.PRIOR_RUNNERS.items()}
    assert len(wanted) == len(kit.PRIOR_RUNNERS) >= 12
    fixtures = work / "fixtures"
    fixtures.mkdir()
    labels = []
    for rev in git("rev-list", "--first-parent", "HEAD").decode("ascii").splitlines():
        if not wanted:
            break
        code = git("show", rev + ":kit.py")
        version = wanted.pop(kit.release_id(code), None)
        if version is None:
            continue
        source = work / version
        source.mkdir()
        (source / "kit.py").write_bytes(code)
        for name in ("policy.json", "LICENSE"):
            (source / name).write_bytes(git("show", rev + ":" + name))
        for mode in ("plain", "sidebar"):
            label = version + "-" + mode
            dest = fixtures / label
            run("init", dest, *(["--sidebar"] if mode == "sidebar" else []), script=source / "kit.py")
            assert (dest / "ws.py").read_bytes() == code
            labels.append(label)
    assert not wanted, ("Use a full checkout. Missing releases", sorted(wanted.values()))
    return fixtures, labels


def files(t):
    assert t.is_dir() and t.resolve()==t
    rows={}
    for p in t.rglob('*'):
        if '.git' in p.relative_to(t).parts or p.is_dir(): continue
        assert p.resolve()==p and p.stat().st_nlink==1
        rows[p.relative_to(t).as_posix()]=hashlib.sha256(p.read_bytes()).hexdigest()
    return rows
def run(*args, script=k/'kit.py', ok=True):
    p=subprocess.run([sys.executable,'-I','-B','-X','utf8',str(script),*map(str,args)],capture_output=True,encoding='utf-8',timeout=100)
    msg=p.stdout+p.stderr
    assert (p.returncode==0)==ok,(args,p.returncode,msg[-700:])
    return msg
def history(root):
    return root.with_name(root.name+'.kit-updates')

def verify(work):
    from concurrent.futures import ThreadPoolExecutor
    fixtures, labels = snapshots(work)
    tests=work/'matrix'
    tests.mkdir()
    modes={}
    for m in ['plain','sidebar']:
        folder=tests/('fresh-'+m)
        run('init',folder,*(['--sidebar'] if m=='sidebar' else []))
        modes[m]=files(folder)
    def check(label):
        mode=label.split('-')[1]
        root=tests/label
        shutil.copytree(fixtures/label,root)
        settings=json.loads((root/'policy.json').read_text())
        settings['review_days']=81
        custom={'policy.json':json.dumps(settings),'.codex/config.toml':'# local tests\n','.agents/skills/local-check/SKILL.md':'personal skill\n','.gitignore':'/local-only/\n','.codex/agents/engineer.toml':'# local agent\n'+(root/'.codex/agents/engineer.toml').read_text(encoding='utf8')}
        for key in ('Output/example.txt','README.md','STATUS.md','CHANGELOG.md'):
            custom['06_Documents/Sample/'+key]='project data '+key
        custom['02_Development/Temp/src/main.py']='project source'
        for key,body in custom.items():
            p=root/key
            p.parent.mkdir(parents=True,exist_ok=True)
            p.write_bytes(body.encode())
        before=files(root)
        h=history(root)
        run('update',root,'--dry-run')
        assert files(root)==before and not h.exists()
        run('update',root)
        after=files(root)
        expected=modes[mode]|{key:before[key] for key in custom}
        assert after==expected,(label,sorted(key for key in after.keys()|expected.keys() if after.get(key)!=expected.get(key)))
        assert run('--version',script=root/'ws.py').strip()==release
        assert 'Already up to date' in run('update',root) and after==files(root)
        z,=h.glob('*.zip')
        run('verify',z)
        restored=tests/('restore-'+label)
        run('restore',z,restored)
        assert files(restored)==before,(label,'restore',set(before)^set(files(restored)))
        later='06_Documents/Sample/later.txt'
        (root/later).write_bytes(b'afterwards')
        run('rollback',root)
        assert files(root)==before|{later:hashlib.sha256(b'afterwards').hexdigest()}
        return (label,len(before),len(after),len(custom))
    with ThreadPoolExecutor(3) as pool:
        results=list(pool.map(check,labels))
    print('Upgrade / restore / rollback verified:',len(results),'x',results[0][3],'custom files')

    import ctypes
    from ctypes import wintypes as wt
    tests=work/'fault'
    tests.mkdir()
    def sample(name,ver='1.3.0-sidebar'):
        root=tests/name
        shutil.copytree(fixtures/ver,root)
        (root/'project-data.txt').write_bytes(b'important project')
        return root,history(root)
    root,h=sample('locked','1.0.0-sidebar')
    before=files(root)
    win=ctypes.WinDLL('kernel32',use_last_error=True)
    create=win.CreateFileW
    create.argtypes=(wt.LPCWSTR,wt.DWORD,wt.DWORD,wt.LPVOID,wt.DWORD,wt.DWORD,wt.HANDLE)
    create.restype=wt.HANDLE
    win.CloseHandle.argtypes=[wt.HANDLE]
    handle=create(str(root/'ws.py'),0x80000000,1,None,3,0,None)
    assert handle!=wt.HANDLE(-1).value,ctypes.get_last_error()
    try:
        output=run('update',root,ok=False)
        assert 'Update rolled back' in output and 'WinError' in output,output[-400:]
        print('Windows lock blocked replacement as expected')
    finally:
        assert win.CloseHandle(handle)
    assert files(root)==before and not (h/'pending.json').exists() and not (root/'.agents/skills/wk-fix').exists()
    run('verify',next(h.glob('*.zip')))
    run('update',root)
    assert run('--version',script=root/'ws.py').strip()==release
    print('locked: unchanged after error; retry OK')
    root,h=sample('interrupted')
    before=files(root)
    hook=textwrap.dedent("""
    import importlib.util,os,sys
    from pathlib import Path
    spec=importlib.util.spec_from_file_location('up',sys.argv[1])
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    real=module.replace_bytes
    def replace(path,data,expected):
        real(path,data,expected)
        if path==Path(sys.argv[2])/'AGENTS.md':
            os._exit(73)
    module.replace_bytes=replace
    module.update_workspace(sys.argv[2])
    """)
    p=subprocess.run([sys.executable,'-I','-B','-X','utf8','-c',hook,str(k/'kit.py'),str(root)],timeout=20)
    assert p.returncode==73,p.returncode
    mid=files(root)
    assert (h/'pending.json').exists() and mid['AGENTS.md']!=before['AGENTS.md'] and mid['ws.py']==before['ws.py']
    assert 'Interrupted update recovered' in run('update',root)
    assert not (h/'pending.json').exists() and before==files(root)
    run('update',root)
    assert run('--version',script=root/'ws.py').strip()==release
    print('interrupted: exit 73, pending recovery and retry OK')
    root,h=sample('unavailable')
    (root/'MANIFEST.json').write_text('existing data')
    before=files(root)
    assert 'Reserved file name' in run('update',root,ok=False)
    assert before==files(root) and not list(h.glob('*.zip')) and not (h/'pending.json').exists()
    print('failed backup: no writes to installation')
    root,h=sample('personal')
    for key in ['AGENTS.md','.agents/skills/wk-handoff/SKILL.md','.codex/agents/engineer.toml']:
        path=root/key
        path.write_bytes(path.read_bytes()+b'\n# custom\n')
    before=files(root)
    output=run('update',root)
    assert output.count('Preserved local file:')>=2,output
    after=files(root)
    additions={name:value for name,value in modes['sidebar'].items()
               if name.startswith('.agents/skills/wk-update/')}
    assert len(additions)==3
    assert after==before|additions|{'ws.py':hashlib.sha256((k/'kit.py').read_bytes()).hexdigest()}
    run('rollback',root)
    assert files(root)==before
    print('custom instructions, agent and skill unchanged, rollback OK')

    root=tests/'removed-updater'
    shutil.copytree(fixtures/'1.5.0-plain',root,
                    ignore=shutil.ignore_patterns('wk-update'))
    before=files(root)
    run('update',root)
    assert not (root/'.agents/skills/wk-update').exists()
    run('rollback',root)
    assert files(root)==before
    print('1.5.0 intentionally absent update skill stays absent')

    for custom in (False,True):
        root=tests/('linked-custom' if custom else 'linked-official')
        shutil.copytree(fixtures/'1.4.0-sidebar',root)
        run('link-skill',root,script=work/'1.5.2/kit.py')
        driver='.agents/skills/wk-update/scripts/update.py'
        if custom:
            (root/driver).write_bytes((root/driver).read_bytes()+b'# customized\n')
        before=files(root)
        run('update',root)
        expected=modes['sidebar'].copy()
        if custom:
            expected[driver]=before[driver]
        assert files(root)==expected
        run('rollback',root)
        assert files(root)==before
    print('Previously linked updater refreshed, edited driver preserved, rollback OK')


if __name__ == '__main__':
    if os.name != 'nt' or not __debug__:
        sys.exit('Requires Windows and assertions')
    with tempfile.TemporaryDirectory(prefix='kit-upgrades-') as location:
        verify(Path(location).resolve())
