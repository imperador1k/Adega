import os, subprocess, tempfile, unittest, sys, json
from unittest.mock import patch
from pathlib import Path
import beta as b


class BetaTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.env = patch.dict(
            os.environ,
            GIT_AUTHOR_NAME="Lab",
            GIT_AUTHOR_EMAIL="lab@example.invalid",
            GIT_COMMITTER_NAME="Lab",
            GIT_COMMITTER_EMAIL="lab@example.invalid",
        )
        self.env.start()
        self.addCleanup(self.env.stop)

    def test_android(self):
        b.git(self.root, "init")
        f = self.root / "app/build.gradle.kts"
        f.parent.mkdir()
        (self.root / "docs/releases/notes").mkdir(parents=True)
        f.write_text('    versionCode = 12\n    versionName = "1.0-rc9.1"\n')
        b.git(self.root, "add", ".")
        b.git(self.root, "commit", "-m", "inicial")
        self.assertEqual(b.prepare(self.root, b.APP, 13, "Novo comando"), 13)
        self.assertIn("versionCode = 13", f.read_text())
        self.assertEqual(
            (self.root / "docs/releases/notes/13.txt").read_text(), "Novo comando"
        )
        self.assertFalse(b.relevant(b.APP, ["README.md", "backend/app.py"]))
        self.assertTrue(b.relevant(b.APP, ["app/src/Remote.kt"]))
        self.assertFalse(b.relevant(b.OS, ["docs/ps2/README.md"]))

    def test_fail_closed(self):
        with patch.object(
            b,
            "output",
            return_value='[{"status":"completed","conclusion":"failure","url":"lab"}]',
        ):
            with self.assertRaises(RuntimeError):
                b.wait_ci(b.OS, "r", "a")
        with patch.object(b, "git", return_value="other"):
            with self.assertRaises(RuntimeError):
                b.current(self.root, "old")

    @unittest.skipUnless(
        os.environ.get("ADEGA_LAB") == "1", "clones irmãos necessários"
    )
    def test_release(self):
        # Local bare targets only, replacing GitHub, CI, Windows credentials and Vercel.
        root = self.root
        workspace = b.HERE.parents[2]
        site = workspace / b.SITE
        src = root / b.OS

        def remote(name):
            return str(root / (name + ".git"))

        for name in (b.OS, b.SITE, b.APP):
            b.git(root, "init", "--bare", "--initial-branch=main", remote(name))
        b.git(root, "clone", "-q", str(workspace / b.OS), str(src))
        b.git(src, "switch", "-c", b.BRANCH)
        with (src / "launcher.py").open("a") as file:
            file.write("\n# lab\n")
        b.git(src, "commit", "-am", "Alteração de teste")
        rev = b.git(src, "rev-parse", "HEAD")
        key = root / "test.pem"
        b.run(root, "openssl", "genpkey", "-algorithm", "ed25519", "-out", key)
        pub = root / "system10.pub"
        b.run(root, "openssl", "pkey", "-in", key, "-pubout", "-out", pub)
        checkout = root / "fixture"
        b.git(root, "clone", "-q", str(site), str(checkout))
        (checkout / "release-public.pem").write_bytes(pub.read_bytes())
        import base64
        mfile = checkout / "public/updates/beta/manifest.json"
        envelope = b.load(mfile)
        raw = root / "raw"
        raw.write_bytes(base64.b64decode(envelope["manifest"]))
        sig = root / "sig"
        b.run(root, "openssl", "pkeyutl", "-sign", "-inkey", key, "-rawin", "-in", raw, "-out", sig)
        envelope["signature"] = base64.b64encode(sig.read_bytes()).decode()
        mfile.write_text(json.dumps(envelope))
        b.git(checkout, "commit", "-am", "Lab key")
        b.git(checkout, "push", remote(b.SITE), "HEAD:main")

        def signer(config, kind, source, dest):
            b.run(
                root,
                "openssl",
                "pkeyutl",
                "-sign",
                "-inkey",
                key,
                "-rawin",
                "-in",
                source,
                "-out",
                dest,
            )

        def validate(repo, base):
            from update import bundle

            p = repo / "public/updates/beta"
            m = bundle.authenticate((p / "manifest.json").read_bytes(), pub, "beta")
            self.assertEqual(m["parts"], ["os"])
            self.assertEqual(m["sequence"], b.version(site, b.OS))
            self.assertEqual(b.sha(p / (m["sha256"] + ".zip")), m["sha256"])
            self.assertEqual(m["files"]["tv/launcher.py"], b.sha(src / "launcher.py"))
            self.assertEqual(b.version(repo, b.APP), b.version(site, b.APP))

        (root / "enabled").touch()
        config = dict(
            state=str(root), root=str(root), keys=str(root), manager="a" * 40, auto=True
        )
        stage = root / "stage"
        stage.mkdir()
        with patch.object(b, "origin", remote), patch.object(
            b, "wait_ci"
        ) as ci, patch.object(b, "PIN", b.sha(pub)), patch.object(
            b, "sign", signer
        ), patch.object(
            b, "validate_site", validate
        ):
            b.process(config, b.OS, rev, stage)
            self.assertEqual(ci.call_count, 3)
            self.assertEqual(
                b.git(root, "--git-dir", remote(b.SITE), "rev-parse", "main"),
                b.git(stage / b.SITE, "rev-parse", "HEAD"),
            )

            app = root / b.APP
            b.git(root, "clone", "-q", str(workspace / b.APP), str(app))
            b.git(app, "switch", "-c", b.BRANCH)
            with (app / "web_remote/style.css").open("a") as out:
                out.write("\n/* local */\n")
            b.git(app, "commit", "-am", "Safari")
            webstage = root / "webstage"
            webstage.mkdir()
            with patch.object(b, "validate_site"):
                b.process(config, b.APP, b.git(app, "rev-parse", "HEAD"), webstage)
            from update import bundle
            feed = webstage / b.SITE / "public/updates/beta"
            m = bundle.authenticate((feed / "manifest.json").read_bytes(), pub, "beta")
            self.assertEqual(m["parts"], ["os", "web"])
            self.assertEqual(m["files"]["tv/launcher.py"], b.sha(src / "launcher.py"))
            self.assertIn("server/afterhours/static/play.js", m["files"])
            self.assertEqual(m["files"]["server/web_remote/style.css"], b.sha(app / "web_remote/style.css"))
            self.assertFalse((root / "Adega.counter").exists())
