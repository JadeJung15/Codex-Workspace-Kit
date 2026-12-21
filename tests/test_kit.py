"""Black-box tests. Each test works under its own temporary directory."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from urllib.parse import parse_qs, urlsplit
import unittest
import zipfile

SRC = Path(__file__).resolve().parents[1]


class Kit(unittest.TestCase):
    def call(self, *args, fail=False):
        installer = args[0] == "init"
        program = SRC / "kit.py" if installer else self.ws / "ws.py"
        r = subprocess.run([sys.executable, "-B", str(program), *map(str,args)],
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, cwd=self.tmp,
                           encoding="utf-8", timeout=20)
        self.assertEqual(r.returncode != 0, fail, r.stdout)
        return r.stdout

    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.tmp = Path(temp.name)
        self.ws = self.tmp / "작업 공간"
        self.call("init", self.ws)

    def test_install_and_sidebar(self):
        self.assertIn("Suggest a short title", (self.ws / "AGENTS.md").read_text("utf-8"))
        self.call("init", self.ws, fail=True)
        alt = self.tmp / "Opt in"
        self.call("init", alt, "--sidebar")
        self.assertIn("current-thread tools", (alt / "AGENTS.md").read_text("utf-8"))
        rules = (alt / "AGENTS.md").read_text("utf-8")
        for tool in ("set_thread_title", "list_threads", "move_thread_to_sidebar_section"):
            self.assertIn("mcp__codex_app__" + tool, rules)
            self.assertNotIn("mcp__codex_app__" + tool, (self.ws / "AGENTS.md").read_text("utf-8"))
        self.assertIn("Follow-ups keep the same title", rules)
        self.assertIn("manual titles take precedence", rules)
        self.assertIn("existing custom placements", rules)
        self.assertIn('list_threads({mode:"recent",limit:8})', rules)
        self.assertIn("pinnedThreads", rules)
        self.assertIn("--context", (self.ws/"AGENTS.md").read_text("utf-8"))
        self.assertIn("--artifact", (self.ws/".agents/skills/wk-handoff/SKILL.md").read_text("utf-8"))
        self.assertEqual(len([line for line in rules.splitlines() if line.startswith("- ")]), 7)
        for root in (self.ws, alt):
            skills = {p.parent.name for p in (root / ".agents/skills").glob("*/SKILL.md")}
            self.assertEqual(skills, {"wk-route", "wk-handoff", "wk-review", "wk-release", "wk-fix"})
        roles = list((alt / ".codex/agents").glob("*.toml"))
        self.assertEqual(len(roles), 5)
        if sys.version_info >= (3,11):
            import tomllib
            for file in roles:
                self.assertIn("developer_instructions", tomllib.loads(file.read_text("utf-8")))

    def test_fix_skill_survives_backup_and_restore(self):
        skill = Path(".agents/skills/wk-fix")
        files = (skill/"SKILL.md", skill/"agents/openai.yaml")
        original = {f: (self.ws/f).read_bytes() for f in files}
        self.assertTrue(all(original.values()))
        self.call("dashboard")
        self.assertIn("Skills<b>5</b>", (self.ws/".dashboard.html").read_text("utf-8"))
        self.call("backup", self.tmp/"copies")
        archive, = (self.tmp/"copies").glob("*.zip")
        self.call("restore", archive, self.tmp/"restored")
        for f in files:
            self.assertEqual((self.tmp/"restored"/f).read_bytes(), original[f])

    def test_local_app_link(self):
        root = self.tmp / "Kit 작업 #1 & 2 + 3%"
        self.call("init", root, "--sidebar")
        self.ws = root
        before = sorted(root.rglob("*"))
        url = self.call("open", "--dry-run").strip()
        parts = urlsplit(url)
        self.assertEqual((parts.scheme, parts.netloc, parts.path, parts.fragment),
                         ("codex", "threads", "/new", ""))
        self.assertEqual(parse_qs(parts.query), {"path": [str(root.resolve())]})
        self.assertTrue(url.isascii())
        self.assertNotIn(" ", url)
        self.assertEqual(before, sorted(root.rglob("*")))

    def test_routes(self):
        before = list(self.ws.rglob("*"))
        for topic, key in [("게임 기획","games"), ("portfolio website","dev"), ("시스템 설정","system"),
                           ("노래 가사","music"), ("포스터 제작","media"), ("시장 조사","docs"),
                           ("prototype","lab")]:
            output = self.call("plan", topic)
            self.assertIn({"music":"음악","games":"게임","dev":"개발","system":"시스템",
                           "media":"영상","docs":"문서","lab":"실험"}[key],output)
        self.assertIn("L0",self.call("plan","설명해 줘"))
        self.assertEqual(sorted(before),sorted(self.ws.rglob("*")))

    def test_korean_question_routes(self):
        for topic in ("웹 현황판은 어떻게 만드나요", "웹 현황판은 어떻게 만드나요?",
                      "웹 앱의 장점은？", "웹 앱은 무엇인가요", "웹 앱도 가능할까요"):
            with self.subTest(topic=topic):
                line = self.call("plan", topic).splitlines()[0]
                self.assertTrue(line.startswith("L0 |") and line.endswith("| dev | chat only"), line)
        self.assertIn("L3 |", self.call("plan", "웹 개발은 가능한가요", "--level", 3))
        self.call("new", "NoFolder", "--topic", "웹 현황판은 어떻게 만드나요", fail=True)
        self.assertEqual(self.call("list"), "")

    def test_document_deliverables_and_software(self):
        for topic in ("웹 앱 사용법 설명서 제작", "웹 설문 질문지 만들기", "앱 설명서를 작성해 주세요"):
            with self.subTest(topic=topic):
                self.assertIn("L2 | 📄 문서·분석 | docs | 06_Documents", self.call("plan", topic))
        for topic in ("웹 현황판 개발", "질문지 생성 웹 앱 개발", "웹 앱 설명서 제작 도구 개발"):
            with self.subTest(topic=topic):
                self.assertIn("L3 | 💻 개발 | dev | 02_Development", self.call("plan", topic))
        self.assertIn("L3 |", self.call("plan", "앱 설명서 제작", "--area", "dev"))
        self.assertIn("L0 |", self.call("plan", "앱 설명서 작성은 어떻게 하나요"))

    def test_levels_and_handoff(self):
        self.call("new","Zero","--level",0,fail=True)
        self.call("new","One","--level",1,"--area","dev")
        self.assertEqual(list((self.ws / "02_Development/One").iterdir()), [])
        for level in (2,3):
            n = "예시 " + str(level)
            self.call("new",n,"--area","dev","--level",level)
            folder = self.ws / "02_Development" / n
            config = json.loads((self.ws/"policy.json").read_text("utf-8"))
            for sub in config["levels"][str(level)]:
                self.assertTrue((folder/sub).is_dir())
            (folder/"STATUS.md").write_text("State: open\nNext: Verify the sample","utf-8")
            self.assertIn(n, self.call("list"))
            self.assertIn("Next: Verify the sample",self.call("handoff",n))

    def test_brief_handoff_preserves_originals(self):
        self.call("new", "Log", "--area", "docs", "--level", 2)
        p = self.ws / "06_Documents/Log"
        log = "first decision\n" + ("old note\n" * 900) + "new decision"
        (p/"CHANGELOG.md").write_text(log, "utf-8")
        (p/"STATUS.md").write_text("Next: verify totals", "utf-8")
        full = self.call("handoff", "Log")
        brief = self.call("handoff", "Log", "--brief")
        self.assertIn("first decision", brief)
        self.assertIn("new decision", brief)
        self.assertIn("Next: verify totals", brief)
        self.assertIn("omitted", brief)
        self.assertLess(len(brief), len(full)//3)
        self.assertIn(log, full)
        self.assertEqual(self.call("handoff", "Log"), full)
        self.call("handoff", "Missing", "--brief", fail=True)

    def context_project(self):
        self.call("new", "Sample", "--area", "docs", "--level", 2)
        return self.ws / "06_Documents/Sample"

    def recorded(self, project, name, data, label="SHA256"):
        sha = hashlib.sha256(data).hexdigest()
        (project/"STATUS.md").write_text(f"State: open\nNext: Check totals\n- {label} · {name} · {sha}\n", "utf-8")

    def context(self, name, fail=False):
        return self.call("handoff", "Sample", "--context", "--artifact", name, fail=fail)

    def test_context_notes_and_scope(self):
        p = self.context_project()
        (p.parent/"AGENTS.md").write_text("area rule", "utf-8")
        (p/"AGENTS.md").write_text("superseded", "utf-8")
        (p/"AGENTS.override.md").write_text("project rule", "utf-8")
        (p/".git").mkdir()
        (p/"CHANGELOG.md").write_text("first\n" + ("history\n"*400) + "last", "utf-8")
        original = self.call("handoff", "Sample")
        result = self.call("handoff", "Sample", "--context")
        for word in ("area rule", "project rule", "Git", "first", "last", "omitted", "README.md", "STATUS.md"):
            self.assertIn(word, result)
        self.assertNotIn("superseded", result)
        self.assertNotIn(str(self.ws), result)
        self.assertEqual(self.call("handoff", "Sample"), original)
        self.call("handoff", "Sample", "--brief", "--context", fail=True)
        self.call("handoff", "Sample", "--artifact", "data.txt", fail=True)
        (self.ws/"01_Music/Sample").mkdir()
        self.call("handoff", "Sample", "--context", fail=True)

    def test_context_verified_text(self):
        p = self.context_project()
        (p/"proof").mkdir()
        rel = "proof/표.csv"
        data = "item,qty\npear,4\n".encode()
        (p/rel).write_bytes(data)
        self.assertNotIn("pear,4", self.context(rel))
        for label in ("SHA256", "검증 파일"):
            self.recorded(p, rel, data, label)
            self.assertIn("pear,4", self.context(rel))
            self.assertNotIn("pear,4", self.call("handoff", "Sample", "--context"))
        with (p/"STATUS.md").open("a", encoding="utf-8") as out:
            out.write("- SHA256 · missing.txt · " + "0"*64 + "\n")
        self.assertNotIn("pear,4", self.context(rel))
        self.recorded(p, rel, data)
        (p/rel).write_bytes(data+b"altered")
        self.assertNotIn("altered", self.context(rel))
        self.assertIn("Review", self.context(rel))
        self.assertEqual((p/rel).read_bytes(),data+b"altered")

    def test_context_bounds(self):
        p = self.context_project()
        for raw, allowed in [(b"z"*8192, True), (b"z"*8193, False),
                             (b"z"*10+b"\x00", False), (b"z"*10+b"\xff", False)]:
            (p/"note.txt").write_bytes(raw)
            self.recorded(p, "note.txt", raw)
            self.assertEqual("zzzz" in self.context("note.txt"), allowed)

    def test_context_rejects_unsafe_preview(self):
        p = self.context_project()
        data = b"sample sentinel"
        for name in ("../outside.txt", "config.json", "credentials.txt", ".env.txt",
                     "a:stream.txt", "access_token.csv", "/file.txt", r"..\file.txt"):
            with self.subTest(name=name):
                if name in ("credentials.txt", ".env.txt", "access_token.csv", "config.json"):
                    (p/name).write_bytes(data)
                self.recorded(p, name, data)
                self.assertNotIn("sample sentinel", self.context(name, fail=True))
        outside = self.tmp/"external.txt"
        outside.write_bytes(data)
        try:
            (p/"alias.txt").hardlink_to(outside)
        except OSError:
            self.skipTest("Hard links unavailable on this volume")
        self.recorded(p,"alias.txt",data)
        self.assertNotIn("sample sentinel", self.context("alias.txt"))

    def test_collisions(self):
        for bad in ("..", "../escape", "NUL", "a/b", " x"):
            self.call("new",bad,fail=True)
        self.call("new","Atlas","--area","dev")
        self.call("new","atlas","--area","music",fail=True)
        (self.ws/"01_Music/Atlas").mkdir()
        self.call("handoff","Atlas",fail=True)

    def test_snapshot(self):
        folder = self.tmp/"backup"
        self.call("new","Collection","--area","music","--level",2)
        work = self.ws/"01_Music/Collection"
        (work/"sample.bin").write_bytes(bytes(range(256)))
        for file in (".env","signing.key","auth.json","trace.log"):
            (work/file).write_text("fixture")
        self.call("backup",self.ws/"nested",fail=True)
        self.call("backup",folder)
        archive = next(folder.glob("*.zip"))
        self.call("verify", archive)
        self.call("restore", archive, self.ws,fail=True)
        target = self.tmp/"Recovered"
        self.call("restore",archive,target)
        restored = target/"01_Music/Collection"
        self.assertTrue((restored/"Source").is_dir())
        self.assertTrue((restored/"Temp").is_dir())
        self.assertTrue((target/"99_Temp").is_dir())
        self.assertEqual((restored/"sample.bin").read_bytes(), bytes(range(256)))
        for file in (".env","signing.key","auth.json","trace.log"):
            self.assertFalse((restored/file).exists())
        self.call("dashboard","--backups",folder)
        self.assertIn("entries verified",(self.ws/".dashboard.html").read_text("utf-8"))

    def test_escaping(self):
        self.call("new","Notes","--area","docs","--level",2)
        (self.ws/"06_Documents/Notes/STATUS.md").write_text("State: <script>1</script>")
        self.call("dashboard")
        page = (self.ws/".dashboard.html").read_text("utf-8")
        self.assertIn("&lt;script&gt;",page)
        self.assertNotIn("<script>",page)

    def test_bad_archive(self):
        for i, name in enumerate(("../outside", "a\\b", "/a", "bad:stream", "CON")):
            path = self.tmp/f"bad{i}.zip"
            with zipfile.ZipFile(path,"w") as z:
                z.writestr(name.replace("\\","/"),"bad")
                z.writestr("MANIFEST.json","{}")
            if "\\" in name:
                # ZipInfo normalizes backslashes on Windows when writing a fixture.
                path.write_bytes(path.read_bytes().replace(b"a/b", b"a\\b"))
            self.assertRegex(self.call("restore",path,self.tmp/"blocked",fail=True),
                             "Unsafe file name|Invalid archive entry")
            self.assertFalse((self.tmp/"blocked").exists())

    def test_corruption(self):
        folder = self.tmp/"copies"
        self.call("backup",folder)
        bad = self.tmp/"modified.zip"
        with zipfile.ZipFile(next(folder.glob("*.zip"))) as src, zipfile.ZipFile(bad,"w") as dst:
            for e in src.infolist():
                dst.writestr(e, b"changed" if e.filename=="AGENTS.md" else src.read(e))
        self.assertIn("checksum mismatch",self.call("verify",bad,fail=True))


if __name__ == "__main__":
    unittest.main()
