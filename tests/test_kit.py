"""Black-box tests. Each test works under its own temporary directory."""
import hashlib
import importlib.util
import os
from unittest.mock import patch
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
            self.assertEqual(skills, {"wk-route", "wk-handoff", "wk-review", "wk-release", "wk-fix", "wk-update"})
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
        self.assertIn("Skills<b>6</b>", (self.ws/".dashboard.html").read_text("utf-8"))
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

    def test_kit_updates_use_system_section_without_capturing_other_topics(self):
        for request in ("업데이트해줘", "업데이트해 줘", "키트 업데이트해 주세요",
                        "키트 최신 버전만 확인해줘", "Update the kit"):
            with self.subTest(request=request):
                self.assertIn("🖥️ 시스템 관리 | other |", self.call("plan", request))
        self.assertIn("💻 개발 | dev |", self.call("plan", "웹 앱 업데이트해줘"))
        self.assertIn("🎵 음악 제작 | music |", self.call("plan", "신곡 가사 업데이트해줘"))
        self.assertIn("📄 문서·분석 | docs |", self.call("plan", "업데이트해줘", "--area", "docs"))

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

    def test_software_deliverable_takes_precedence_over_media_topic(self):
        for topic in ("이미지 편집 앱 개발", "음악 추천 앱 개발", "음악 추천 앱을 개발해 줘",
                      "영상 편집 프로그램을 만들어 주세요",
                      "음악 검색 웹사이트 구축", "build a music app", "image editor app development"):
            with self.subTest(topic=topic):
                self.assertIn("L3 | 💻 개발 | dev | 02_Development", self.call("plan", topic))
        self.call("new", "Player", "--topic", "음악 추천 앱 개발")
        folder = self.ws / "02_Development/Player"
        self.assertTrue((folder / "src").is_dir())
        self.assertTrue((folder / "AGENTS.md").is_file())

    def test_media_and_document_deliverables_keep_their_own_routes(self):
        for topic, expected in [
            ("음악 추천 앱 썸네일 제작", "L2 | 🎬 영상·이미지 | creative"),
            ("이미지 편집 앱 개발 포스터", "L2 | 🎬 영상·이미지 | creative"),
            ("음악 앱용 신곡 작곡", "L2 | 🎵 음악 제작 | music"),
            ("음악 추천 앱 설명서 작성", "L2 | 📄 문서·분석 | docs"),
            ("음악 게임 앱 개발", "L3 | 🎮 게임 | games"),
            ("음악 추천 앱 개발은 어떻게 하나요?", "L0 |"),
        ]:
            with self.subTest(topic=topic):
                self.assertIn(expected, self.call("plan", topic))
        self.assertIn("L1 | 🎵 음악 제작 | music", self.call(
            "plan", "음악 추천 앱 개발", "--area", "music", "--level", 1))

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

    def test_new_rejects_names_that_would_never_be_backed_up(self):
        for name in ("id_rsa", "ID_ED25519"):
            with self.subTest(name=name):
                self.call("new", name, "--area", "dev", "--level", 1, fail=True)
                self.assertFalse((self.ws / "02_Development" / name).exists())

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

    def test_restore_projects_named_like_excluded_directories(self):
        cases = [("02_Development", "dev", "Temp", 3, "src/main.py"),
                 ("01_Music", "music", "99_Temp", 2, "Source/score.txt"),
                 ("06_Documents", "docs", "NoDe_MoDuLeS", 1, "notes.txt"),
                 ("00_Inbox", "inbox", "Temp2", 2, "Output/report.txt")]
        for area, owner, name, level, filename in cases:
            self.call("new", name, "--area", owner, "--level", level)
            project = self.ws / area / name
            (project / filename).write_bytes(name.encode())
            for excluded in ("Temp", "99_Temp", "node_modules", ".git", "02_Development/Temp"):
                folder = project / excluded
                folder.mkdir(exist_ok=True, parents=True)
                (folder / "excluded.txt").write_bytes(b"scratch")
            for excluded in (".env", "id_rsa", "example.key"):
                (project / excluded).write_bytes(b"fixture")
        (self.ws / "99_Temp/excluded.txt").write_bytes(b"scratch")
        (self.ws / "02_Development/id_rsa").write_bytes(b"fixture")
        for ignored in ("id_ed25519", ".git", ".ssh", ".venv", "__pycache__"):
            folder = self.ws / "02_Development" / ignored
            folder.mkdir()
            (folder / "excluded.txt").write_bytes(b"fixture")
        self.call("backup", self.tmp / "copies")
        archive, = (self.tmp / "copies").glob("*.zip")
        self.call("verify", archive)
        restored = self.tmp / "restored"
        self.call("restore", archive, restored)
        for area, _, name, level, filename in cases:
            with self.subTest(name=name):
                rel = Path(area) / name
                self.assertTrue((restored / rel / filename).is_file(), name)
                self.assertEqual((restored / rel / filename).read_bytes(), name.encode())
                if level >= 2:
                    for note in ("README.md", "STATUS.md", "CHANGELOG.md"):
                        self.assertEqual((restored / rel / note).read_bytes(),
                                         (self.ws / rel / note).read_bytes())
        for excluded in ("excluded.txt", ".env", "id_rsa", "example.key"):
            self.assertEqual(list(restored.rglob(excluded)), [])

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

    def driver(self):
        path = self.ws/".agents/skills/wk-update/scripts/update.py"
        spec = importlib.util.spec_from_file_location("chat_update", path)
        driver = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(driver)
        self.assertEqual(driver.ROOT, self.ws.resolve())
        return driver

    def test_link_skill_and_protect_existing(self):
        skill = self.ws/".agents/skills/wk-update"
        saved = self.tmp/"saved"
        before = self.tree()
        skill.rename(saved)
        self.call_installer("link-skill", self.ws)
        self.assertEqual(self.tree(), before)
        self.assertIn("already linked", self.call_installer("link-skill", self.ws))
        (skill/"SKILL.md").write_bytes(b"local")
        edited = self.tree()
        self.call_installer("link-skill", self.ws, fail=True)
        self.assertEqual(self.tree(), edited)
        self.assertFalse(self.history().exists())

    def test_current_kit_needs_one_request_unless_recovery_pending(self):
        d = self.driver()
        code = (self.ws/"ws.py").read_bytes()
        sha = hashlib.sha1(f"blob {len(code)}\0".encode()+code, usedforsecurity=False).hexdigest()
        entry = {"filename":"kit.py", "status":"modified", "sha":sha}
        head = {"sha":"1"*40, "commit":{"tree":{"sha":"2"*40}}, "files":[entry]}
        before = self.tree()
        with patch.object(Path,"cwd",return_value=d.ROOT), \
                patch.object(d,"get",side_effect=[head, head, head, TimeoutError("tree")]) as get:
            d.update(check=True)
            d.update()
            self.assertEqual([c.args[0] for c in get.call_args_list], ["/commits/stable"]*2)
            self.assertFalse(self.history().exists())
            self.history().mkdir()
            (self.history()/"pending.json").write_bytes(b"pending")
            with self.assertRaisesRegex(TimeoutError,"tree"):
                d.update()
            self.assertEqual(get.call_args.args[0], "/git/trees/"+"2"*40)
        self.assertEqual(self.tree(), before)

    def test_inconclusive_commit_needs_a_verified_tree(self):
        d = self.driver()
        code = (self.ws/"ws.py").read_bytes()
        sha = hashlib.sha1(f"blob {len(code)}\0".encode()+code, usedforsecurity=False).hexdigest()
        item = {"filename":"kit.py", "status":"modified", "sha":sha}
        for changed in [[], [dict(item,status="removed")], [item,item], [dict(item,sha="4"*40)]]:
            head = {"sha":"1"*40, "commit":{"tree":{"sha":"2"*40}}, "files":changed}
            result = {"sha":"2"*40, "truncated":False, "tree":[
                {"path":name, "type":"blob", "mode":"100644", "size":len(code), "sha":sha}
                for name in d.NEEDED]}
            with patch.object(Path,"cwd",return_value=d.ROOT), \
                    patch.object(d,"get",side_effect=[head,result]) as get:
                d.update()
                self.assertEqual(get.call_count,2)

    def test_chat_rate_limits_and_access_denied(self):
        before = self.tree()
        for status,headers,body,want in [
                (403,{"X-RateLimit-Remaining":"0","X-RateLimit-Reset":"1700000120"},b"",
                 "2023-11-15 07:15:20 KST"),
                (429,{"Retry-After":"30"},b"","2023-11-15 07:13:50 KST"),
                (403,{"Retry-After":"180","X-RateLimit-Remaining":"0","X-RateLimit-Reset":"1700000120"},
                 b"","2023-11-15 07:16:20 KST"),
                (403,{},b"secondary rate limit","2023-11-15 07:14:20 KST"),
                (429,{"Retry-After":"bad"},b"","2023-11-15 07:14:20 KST"),
                (403,{"X-RateLimit-Remaining":"12"},b"private message","access denied")]:
            d = self.driver()
            with self.subTest(status=status,headers=headers), patch.object(Path,"cwd",return_value=d.ROOT), \
                    patch("time.time",return_value=1700000000), \
                    patch.object(d.http.client,"HTTPSConnection") as https:
                response = https.return_value.getresponse.return_value
                response.status = status
                response.getheader.side_effect = headers.get
                response.read.return_value = body
                with self.assertRaisesRegex(ValueError,want) as error:
                    d.update()
                self.assertIn("HTTP "+str(status),str(error.exception))
                self.assertNotIn("private message",str(error.exception))
                self.assertEqual("rate limit" in str(error.exception),want!="access denied")
                https.return_value.request.assert_called_once()
                https.return_value.close.assert_called_once()
        self.assertEqual(before,self.tree())
        self.assertFalse(self.history().exists())

    def test_chat_last_request_can_finish_but_never_overruns(self):
        before = self.tree()
        for matched in [True,False]:
            d = self.driver()
            code = (self.ws/"ws.py").read_bytes()
            item = {"filename":"kit.py", "status":"modified", "sha":d.blob_id(code)}
            head = {"sha":"1"*40, "commit":{"tree":{"sha":"2"*40}}, "files":[item] if matched else []}
            with patch.object(Path,"cwd",return_value=d.ROOT), patch.object(d.http.client,"HTTPSConnection") as https:
                response = https.return_value.getresponse.return_value
                response.status = 200
                response.read.return_value = json.dumps(head).encode()
                response.getheader.side_effect = {"X-RateLimit-Remaining":"0"}.get
                if matched:
                    d.update()
                else:
                    with self.assertRaisesRegex(ValueError,"rate limit reached"):
                        d.update()
                self.assertEqual(d.requests_sent,1)
                https.return_value.request.assert_called_once()
        self.assertEqual(before,self.tree())
        self.assertFalse(self.history().exists())

    def test_chat_reuses_only_exact_local_files(self):
        import base64
        d = self.driver()
        data = (self.ws/"policy.json").read_bytes()
        sha = d.blob_id(data)
        blob = {"sha":sha, "size":len(data), "encoding":"base64", "content":base64.b64encode(data).decode()}
        with patch.object(d,"get",return_value=blob) as get:
            self.assertEqual(d.fetch((sha,len(data)),data),data)
            get.assert_not_called()
            self.assertEqual(d.fetch((sha,len(data)),b"!"+data[1:]),data)
            get.assert_called_once_with("/git/blobs/"+sha)

    def test_chat_uses_one_commit_and_verifies_blobs(self):
        import base64
        d = self.driver()
        code = (self.ws/"ws.py").read_bytes()
        head, tree = "1"*40, "2"*40
        sha = hashlib.sha1(f"blob {len(code)}\0".encode()+code, usedforsecurity=False).hexdigest()
        entries = [{"path": name, "mode": "100644", "type": "blob", "size": len(code), "sha": sha}
                   for name in d.NEEDED]
        blob = {"sha": sha, "size": len(code), "encoding": "base64",
                "content": base64.b64encode(code).decode()}
        reply = {"/commits/stable": {"sha": head, "commit": {"tree": {"sha": tree}}},
                 "/git/trees/"+tree: {"sha": tree, "truncated": False, "tree": entries},
                 "/git/blobs/"+sha: blob}
        before = self.tree()
        with patch.object(d,"get",side_effect=reply.__getitem__), patch.object(Path,"cwd",return_value=d.ROOT), \
                patch.object(d.subprocess,"run",side_effect=AssertionError("unexpected updater")):
            d.update(check=True)
            d.update()
            (self.ws/"ws.py").write_bytes(code+b"# edited\n")
            with self.assertRaisesRegex(ValueError,"same version"):
                d.update()
            blob["content"] = base64.b64encode(b"X"+code[1:]).decode()
            with self.assertRaisesRegex(ValueError,"does not match"):
                d.update()
            (self.ws/"ws.py").write_bytes(code)
            entries[0]["mode"] = "120000"
            with self.assertRaisesRegex(ValueError,"Invalid release"):
                d.update()
            reply["/commits/stable"]["sha"] = "../other"
            with self.assertRaisesRegex(ValueError,"Invalid Git"):
                d.update()
        self.assertEqual(self.tree(), before)
        self.assertFalse(self.history().exists())

    def test_chat_refuses_downgrade_and_offline_error(self):
        d = self.driver()
        before = self.tree()
        with patch.object(Path,"cwd",return_value=d.ROOT), \
                patch.object(d,"release",return_value=("pinned",{"kit.py":None})), \
                patch.object(d,"fetch",return_value=b'VERSION = "0.0.1"\n'):
            with self.assertRaisesRegex(ValueError,"downgrade"):
                d.update()
        with patch.object(Path,"cwd",return_value=d.ROOT), \
                patch.object(d,"get",side_effect=TimeoutError("offline")):
            with self.assertRaises(TimeoutError):
                d.update()
        self.assertEqual(self.tree(),before)
        self.assertFalse(self.history().exists())

    def test_chat_rejects_redirect_and_wrong_directory(self):
        d = self.driver()
        before = self.tree()
        with patch.object(d.http.client,"HTTPSConnection") as https:
            with patch.object(Path,"cwd",return_value=self.tmp):
                with self.assertRaisesRegex(ValueError,"root"):
                    d.update()
            https.assert_not_called()
            https.return_value.getresponse.return_value.status = 302
            with self.assertRaisesRegex(ValueError,"HTTP 302"):
                d.release()
            https.assert_called_once_with("api.github.com",timeout=20)
            https.return_value.close.assert_called_once()
        self.assertEqual(self.tree(),before)

    def test_update_guards_and_repeat(self):
        before = self.tree()
        self.assertIn("up to date", self.call_installer("update", self.ws))
        self.assertEqual(self.tree(), before)
        self.call_installer("update", self.tmp / "unknown", fail=True)
        (self.ws / "ws.py").write_text("raise SystemExit('never run')", "utf-8")
        before = self.tree()
        self.assertIn("unrecognized", self.call_installer("update", self.ws, fail=True))
        self.assertEqual(self.tree(), before)
        self.assertFalse(self.history().exists())

    def call_installer(self, *args, fail=False):
        r = subprocess.run([sys.executable, "-I", "-B", str(SRC/"kit.py"), *map(str,args)],
                           capture_output=True, encoding="utf-8", cwd=self.tmp, timeout=20)
        self.assertEqual(bool(r.returncode), fail, r.stdout + r.stderr)
        return r.stdout + r.stderr

    def history(self):
        return self.ws.with_name(self.ws.name + ".kit-updates")

    def tree(self):
        return {p.relative_to(self.ws).as_posix(): p.read_bytes() if p.is_file() else None
                for p in self.ws.rglob("*")}

    def earlier(self):
        # A local test double registered only in this process. No old program is executed.
        spec = importlib.util.spec_from_file_location("release", SRC/"kit.py")
        kit = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(kit)
        old = b"# previous application\n"
        (self.ws/"ws.py").write_bytes(old)
        kit.PRIOR_RUNNERS["1.0.0"] = kit.release_id(old)
        rule = b"# previous default\n"
        (self.ws/"AGENTS.md").write_bytes(rule)
        kit.PRIOR_TEMPLATES["AGENTS.md"][kit.release_id(rule)] = "1.0.0"
        for rel in ("SKILL.md","agents/openai.yaml"):
            (self.ws/".agents/skills/wk-fix"/rel).unlink()
        (self.ws/".agents/skills/wk-fix/agents").rmdir()
        (self.ws/".agents/skills/wk-fix").rmdir()
        return kit

    def test_update_and_selective_rollback(self):
        kit = self.earlier()
        (self.ws/"AGENTS.md").write_text("My custom instructions", "utf-8")
        settings = self.ws/".codex/config.toml"
        settings.write_text("# local settings", "utf-8")
        before = self.tree()
        kit.update_workspace(self.ws, dry_run=True)
        self.assertFalse(self.history().exists())
        self.assertEqual(before, self.tree())
        kit.update_workspace(self.ws)
        self.assertTrue((self.ws/".agents/skills/wk-fix/SKILL.md").is_file())
        self.assertEqual((self.ws/"AGENTS.md").read_text("utf-8"), "My custom instructions")
        self.assertEqual(settings.read_bytes(),before[".codex/config.toml"])
        archive, = self.history().glob("*.zip")
        self.call_installer("verify",archive)
        later = self.ws/"06_Documents/later.txt"
        later.write_text("new work", "utf-8")
        kit.update_workspace(self.ws, rollback=True)
        self.assertEqual(self.tree(),{**before,"06_Documents/later.txt":b"new work"})

    def test_missing_instructions_stop_before_backup(self):
        kit = self.earlier()
        (self.ws/"AGENTS.md").unlink()
        before = self.tree()
        with self.assertRaisesRegex(ValueError, "AGENTS.md is required"):
            kit.update_workspace(self.ws)
        self.assertEqual(before, self.tree())
        self.assertFalse(self.history().exists())

    def test_deleted_skill_stays_absent(self):
        kit = self.earlier()
        absent = self.ws/".agents/skills/wk-review/SKILL.md"
        absent.unlink()
        before = self.tree()
        kit.update_workspace(self.ws)
        self.assertFalse(absent.exists())
        kit.update_workspace(self.ws, rollback=True)
        self.assertEqual(before, self.tree())

    def test_failed_backup_stops_before_writes(self):
        kit = self.earlier()
        before = self.tree()
        with patch.object(kit, "extract", side_effect=OSError("mock backup failure")):
            with self.assertRaises(OSError):
                kit.update_workspace(self.ws)
        self.assertEqual(before, self.tree())
        self.assertFalse((self.history()/"pending.json").exists())

    def test_unowned_history_preserved(self):
        kit = self.earlier()
        self.history().mkdir()
        note = self.history()/"last.json"
        note.write_bytes(b"unrelated file")
        before = self.tree()
        with self.assertRaisesRegex(ValueError,"already exists"):
            kit.update_workspace(self.ws)
        self.assertEqual(note.read_bytes(), b"unrelated file")
        self.assertEqual(before, self.tree())

    def test_pending_recovery(self):
        kit = self.earlier()
        before = self.tree()
        kit.update_workspace(self.ws)
        (self.history()/"last.json").rename(self.history()/"pending.json")
        (self.ws/"ws.py").write_bytes(before["ws.py"])
        kit.update_workspace(self.ws)
        self.assertEqual(before, self.tree())
        self.assertFalse((self.history()/"pending.json").exists())

    def test_managed_link_refused(self):
        kit = self.earlier()
        original = self.tmp / "instructions.txt"
        original.write_bytes(b"user data")
        (self.ws/"AGENTS.md").unlink()
        try:
            (self.ws/"AGENTS.md").hardlink_to(original)
        except OSError:
            self.skipTest("Hard links unavailable on this volume")
        before = self.tree()
        with self.assertRaises(ValueError):
            kit.update_workspace(self.ws)
        self.assertEqual(before, self.tree())
        self.assertEqual(original.read_bytes(), b"user data")

    def test_failed_update_restores_previous_files(self):
        kit = self.earlier()
        before = self.tree()
        replace = os.replace
        def fail_runner(src, dst):
            if Path(dst) == self.ws/"ws.py":
                self.assertNotEqual(before["AGENTS.md"], (self.ws/"AGENTS.md").read_bytes())
                raise PermissionError("mock sharing violation")
            return replace(src,dst)
        with patch.object(kit.os, "replace", side_effect=fail_runner):
            with self.assertRaisesRegex(RuntimeError,"rolled back"):
                kit.update_workspace(self.ws)
        self.assertEqual(before, self.tree())
        self.assertFalse((self.history()/"pending.json").exists())
        kit.update_workspace(self.ws)
        self.assertEqual((self.ws/"ws.py").read_bytes(),(SRC/"kit.py").read_bytes())

    def test_rollback_protects_later_edits_and_rejects_corruption(self):
        kit = self.earlier()
        kit.update_workspace(self.ws)
        path = self.ws/"AGENTS.md"
        original = path.read_bytes()
        path.write_bytes(b"user edit")
        edited = self.tree()
        with self.assertRaisesRegex(ValueError,"changed"):
            kit.update_workspace(self.ws, rollback=True)
        self.assertEqual(self.tree(), edited)
        path.write_bytes(original)
        archive, = self.history().glob("*.zip")
        archive.write_bytes(b"invalid archive")
        before = self.tree()
        with self.assertRaises(ValueError):
            kit.update_workspace(self.ws, rollback=True)
        self.assertEqual(before,self.tree())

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
