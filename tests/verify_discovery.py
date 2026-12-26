"""Read-only prompt discovery for synthetic workspaces, no access to personal profiles."""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

base=Path(__file__).resolve().parents[1]
expected={"wk_router","wk_engineer","wk_producer","wk_evidence","wk_reviewer"}
skills={"wk-handoff","wk-route","wk-review","wk-release","wk-fix","wk-update"}
codex=shutil.which("codex.exe") or shutil.which("codex")
assert codex
with tempfile.TemporaryDirectory(prefix="kit-discovery-") as t:
    scratch=Path(t)
    kit=scratch/"fixture"
    subprocess.run([sys.executable,"-I","-B",str(base/"kit.py"),"init",str(kit),"--sidebar"],
                   check=True,stdout=subprocess.DEVNULL)
    subprocess.run(["git","init","--quiet","-b","test",str(kit)],check=True)
    for trust in ("untrusted","trusted"):
        profile=scratch/trust
        profile.mkdir()
        settings='[projects.'+json.dumps(str(kit))+']\ntrust_level = "'+trust+'"\n'
        (profile/"config.toml").write_text(settings,encoding="utf-8")
        env={k:v for k,v in os.environ.items() if k.upper() in {
            "PATH","PATHEXT","SYSTEMROOT","COMSPEC","TMP","TEMP","LANG","LC_ALL"}}
        env["HOME"]=env["USERPROFILE"]=str(profile)
        env["CODEX_HOME"]=str(profile)
        r=subprocess.run([codex,"debug","prompt-input","Inspect local registration only."],cwd=kit,env=env,
                         stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=90)
        r.check_returncode()
        raw=r.stdout.decode("utf-8","replace")
        roles=set(re.findall(r"wk_(?:engineer|producer|reviewer|router|evidence)\b",raw))
        names=set(re.findall(r"wk-(?:handoff|route|review|release|fix|update)\b",raw))
        print(trust,sorted(names),sorted(roles), "sidebar instructions", "Sidebar mode is enabled" in raw)
        assert names==skills
        assert roles==(expected if trust=="trusted" else set())
        assert ("Sidebar mode is enabled" in raw) == (trust=="trusted")
        for name in skills:
            assert name + "/SKILL.md" in raw
        if trust=="trusted":
            for file in (kit/".codex/agents").glob("*.toml"):
                data=file.read_text(encoding="utf-8")
                role=re.search(r'^name = "([^"]+)"',data,re.M)[1]
                description=re.search(r'^description = "([^"]+)"',data,re.M)[1]
                assert role+": {" in raw and description in raw
            print("All five role descriptions match the shipped profiles.")

raise AssertionError("Intentional failure to verify automatic registration of the new CI check")
