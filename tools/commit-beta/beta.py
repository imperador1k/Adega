"""One local Windows publisher. Only explicit commits on beta/sofa are eligible."""

import argparse, base64, hashlib, json, os, re, subprocess, sys, tempfile, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
BRANCH = "beta/sofa"
APP = "Adega"
OS = "ADEGA-OS"
SITE = "Adega-Website"
PIN = "bed5289ed3d4c1d19d022733b8078c82eee99433d13a1de4decf2ff22dba3c58"
CERT = "9cbbfe9ba84badec155fa58187791c711dc22147a808bef72bd2e9d1bc2796b8"
WORKFLOW = {APP: "android-validation.yml", OS: "kiosk.yml", SITE: "distribution.yml"}


def require(ok, reason):
    if not ok:
        raise RuntimeError(reason)


def run(root, *args):
    subprocess.run(args, cwd=root, check=True)


def output(root, *args):
    return subprocess.check_output(args, cwd=root, encoding="utf-8").strip()


def git(root, *args):
    return output(root, "git", *args)


def sha(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def origin(name):
    return "https://github.com/imperador1k/" + name + ".git"


def load(file):
    return json.loads(file.read_bytes())


def version(site, name):
    public = site / "public"
    if name == APP:
        return 1 + max(
            int((site / "last-version-code.txt").read_text()),
            *(
                load(public / p / "version.json").get("versionCode", 0)
                for p in ("", "beta")
            ),
        )
    numbers = [
        json.loads(base64.b64decode(load(f)["manifest"]))["sequence"]
        for f in (public / "updates").glob("*/manifest.json")
    ]
    return max(numbers) + 1


WEB = ("web_remote/", "afterhours/static/")


def web_items(src):
    from update import bundle

    files = git(src, "ls-files", "--", *WEB).splitlines()
    require({"web_remote/index.html", "afterhours/static/index.html"} <= set(files),
            "Faltam páginas de entrada")
    for path in files:
        file = src / path
        require(bundle.name("server/" + path) == "web" and file.resolve() == file
                and file.is_file() and file.suffix in {".js", ".css", ".html", ".svg",
                ".webmanifest", ".png", ".webp", ".woff2", ".jpg", ".ttf", ".json"},
                "Recurso web inválido")
        if file.suffix == ".js":
            run(src, "node", "--check", str(file))
        yield "server/" + path, file.read_bytes()


def carry(site, temp, part, commits):
    from update import bundle

    feed = site / "public/updates/beta"
    old = bundle.authenticate((feed / "manifest.json").read_bytes(),
                              site / "release-public.pem", "beta")
    require(set(old["parts"]) <= {"os", "web"}, "Rever pacote de sistema completo")
    if part not in old["parts"]:
        return []
    folder = temp / "previous"
    bundle.unpack(feed / (old["sha256"] + ".zip"), old, folder)
    source = OS if part == "os" else APP
    commits[source] = old["commits"][source]
    return [(k, (folder / k).read_bytes()) for k in old["files"] if bundle.name(k) == part]


def relevant(name, files):
    if name == APP:
        return any(
            f.startswith(("app/", "gradle/", *WEB)) or f.endswith(".kts") for f in files
        )
    return any(
        f.startswith("adega_ui/") or f in ("launcher.py", "kiosk_remote.py")
        for f in files
    )


def prepare(src, name, n, notes):
    if name == OS:
        manifest = src / "scripts/release.json"
        files = {}
        for path in git(
            src, "ls-files", "--", "adega_ui", "launcher.py", "kiosk_remote.py"
        ).splitlines():
            file = src / path
            require(
                file.resolve() == file
                and file.is_file()
                and file.suffix
                in {
                    ".py",
                    ".css",
                    ".svg",
                    ".png",
                    ".jpg",
                    ".ttf",
                    ".json",
                    ".webp",
                    ".woff2",
                    ".txt",
                },
                "Recurso inesperado " + path,
            )
            files[path] = sha(file)
        manifest.write_bytes(
            (json.dumps(files, sort_keys=True, indent=2) + "\n").encode()
        )
        run(src, sys.executable, "-IB", "scripts/deploy.py", "source")
        git(src, "add", "scripts/release.json")
    else:
        f = src / "app/build.gradle.kts"
        data = f.read_text(encoding="utf-8")
        match = re.findall(r"(?m)^\s*versionCode\s*=\s*(\d+)\s*$", data)
        require(len(match) == 1, "versionCode ambíguo")
        n = max(n, int(match[0]))
        data = re.sub(r"(?m)^(\s*versionCode\s*=\s*)\d+", lambda m: m[1] + str(n), data)
        data, count = re.subn(
            r'(?m)^(\s*versionName\s*=\s*)"[^"]+"',
            lambda m: m[1] + f'"1.0-beta.{n}"',
            data,
        )
        require(count == 1, "versionName ambíguo")
        f.write_bytes(data.encode())
        note = src / f"docs/releases/notes/{n}.txt"
        note.write_bytes(notes.encode())
        git(src, "add", str(f), str(note))
    git(src, "commit", "--allow-empty", "-m", f"Preparar Beta {n}")
    return n


def wait_ci(name, branch, rev, limit=2400, workflow=None):
    until = time.monotonic() + limit
    while time.monotonic() < until:
        rows = json.loads(
            output(
                HERE,
                "gh",
                "run",
                "list",
                "-R",
                "imperador1k/" + name,
                "--workflow",
                workflow or WORKFLOW[name],
                "--branch",
                branch,
                "--commit",
                rev,
                "--event",
                "push",
                "--json",
                "status,conclusion,url",
            )
        )
        if rows and rows[0]["status"] == "completed":
            require(
                rows[0]["conclusion"] == "success",
                "Falha de validação " + rows[0]["url"],
            )
            print(rows[0]["url"], flush=True)
            return
        time.sleep(15)
    raise RuntimeError("Tempo limite do GitHub Actions")


def push(repo, name, rev, branch):
    run(repo, "git", "push", origin(name), rev + ":refs/heads/" + branch)


def snapshot(root, name, rev, dest):
    run(
        HERE,
        "git",
        "-c",
        "core.autocrlf=false",
        "clone",
        "--no-local",
        "--no-checkout",
        str(root / name),
        str(dest),
    )
    git(dest, "config", "core.autocrlf", "false")
    git(dest, "config", "core.longpaths", "true")
    git(dest, "checkout", "--detach", rev)


def current(repo, rev):
    require(
        git(repo, "rev-parse", "refs/heads/" + BRANCH) == rev, "Commit ultrapassado"
    )


def validate_site(site, base):
    for tool in ("feed", "verify_release"):
        run(site, sys.executable, "-B", f"scripts/{tool}.py", "--base", base)
    run(site, "npm.cmd", "ci")
    run(site, "npm.cmd", "run", "build")
    run(site, "node", "scripts/audit-dist.mjs")


def reserve(ledger, n):
    pending = ledger.with_suffix(".next")
    pending.write_text(str(n))
    pending.replace(ledger)


def process(config, name, rev, temp):
    root = Path(config["root"])
    local = root / name
    current(local, rev)
    subject = git(local, "log", "-1", "--format=%s", rev)
    require(subject and len(subject) <= 240, "Assunto de commit inválido")
    notes = subject.removeprefix("beta: ").strip()
    require(bool(notes), "Notas vazias")
    site = temp / SITE
    src = temp / name
    snapshot(root, name, rev, src)
    run(
        HERE,
        "git",
        "-c",
        "core.autocrlf=false",
        "clone",
        "--single-branch",
        "--branch",
        "main",
        origin(SITE),
        str(site),
    )
    git(site, "config", "core.autocrlf", "false")
    base = git(site, "rev-parse", "HEAD")
    require(
        sha(site / "release-public.pem") == PIN
        and (site / "distribution-cert.sha256").read_text().strip() == CERT,
        "Chave de distribuição divergente",
    )
    key = Path(config["keys"])
    require(sha(key / "system10.pub") == PIN, "Chave local divergente")
    push(local, name, rev, BRANCH)
    # Reserve monotonically even if a signed review fails or is superseded.
    ledger = Path(config["state"]) / (name + ".counter")
    floor = max(
        version(site, name), int(ledger.read_text()) + 1 if ledger.exists() else 1
    )
    changes = git(local, "diff", "--name-only", rev + "^", rev).splitlines()
    web = name == APP and any(f.startswith(WEB) for f in changes)
    android = name == APP and relevant(APP, [f for f in changes if not f.startswith(WEB)])
    if name == OS or android:
        n = prepare(src, name, floor, notes)
        reserve(ledger, n)
    if web:
        counter = Path(config["state"]) / (OS + ".counter")
        sequence = max(version(site, OS), int(counter.read_text()) + 1 if counter.exists() else 1)
        reserve(counter, sequence)
    build = git(src, "rev-parse", "HEAD")
    branch = "ci/beta-" + rev[:16] + "-" + build[:10]
    push(src, name, build, branch)
    if web:
        wait_ci(name, branch, build, workflow="services.yml")
    if name == OS or android:
        wait_ci(name, branch, build)
    current(local, rev)
    paths = []
    if android:
        run(
            src,
            str(src / "gradlew.bat"),
            "--no-daemon",
            "--max-workers=2",
            "testDebugUnitTest",
            "lintRelease",
            "assembleRelease",
        )
        unsigned = src / "app/build/outputs/apk/release/app-release-unsigned.apk"
        apk = temp / "release.apk"
        aligned = temp / "aligned.apk"
        run(temp, "zipalign.exe", "-P", "16", "4", str(unsigned), str(aligned))
        sign(config, "android", aligned, apk)
        run(temp, "zipalign.exe", "-c", "-P", "16", "4", str(apk))
        run(
            site,
            sys.executable,
            "-B",
            "scripts/channel.py",
            "beta",
            str(apk),
            str(src / f"docs/releases/notes/{n}.txt"),
            "--approve",
            sha(apk),
        )
        meta = load(site / "public/beta/version.json")
        require(
            meta["versionCode"] == n and meta["versionName"] == f"1.0-beta.{n}",
            "Versão divergente",
        )
        paths = ["public/beta/version.json", "public" + meta["path"]]
    if name == OS or web:
        from update import bundle

        now = int(time.time())
        commits = {OS: build, SITE: base, APP: config["manager"]}
        folder = temp / "bundle"
        if web:
            n = sequence
            commits = {APP: build, SITE: base}
            items = list(web_items(src))
            items += carry(site, temp, "os", commits)
            require(OS in commits, "Falta a base da televisão")
        else:
            items = [("tv/" + k, (src / k).read_bytes())
                     for k in load(src / "scripts/release.json")]
            items += carry(site, temp, "web", commits)
        m = bundle.package(
            items,
            folder,
            sorted({bundle.name(k) for k, _ in items}),
            version=f"1.0-beta.{n}",
            channel="beta",
            commits=commits,
            sequence=n,
            notes=notes,
            created=now,
            expires=now + 2592000,
        )
        raw = folder / "unsigned.json"
        sig = temp / "signed"
        sign(config, "os", raw, sig)
        env = bundle.encode(
            dict(
                manifest=base64.b64encode(raw.read_bytes()).decode(),
                signature=base64.b64encode(sig.read_bytes()).decode(),
            )
        )
        bundle.authenticate(env, site / "release-public.pem", "beta")
        feed = site / "public/updates/beta"
        file = m["sha256"] + ".zip"
        require(not (feed / file).exists(), "Pacote já distribuído")
        (folder / file).replace(feed / file)
        (feed / "manifest.json").write_bytes(env)
        paths += ["public/updates/beta/" + x for x in ("manifest.json", file)]
    git(site, "add", "-f", "--", *paths)
    git(site, "commit", "-m", f"Beta {name} {n} · {rev}")
    release = git(site, "rev-parse", "HEAD")
    require(
        set(git(site, "diff", "--name-only", base, release).splitlines()) == set(paths),
        "Alterações inesperadas",
    )
    validate_site(site, base)
    current(local, rev)
    review = "review/beta-" + release[:16]
    push(site, SITE, release, review)
    wait_ci(SITE, review, release)
    current(local, rev)
    require(
        git(site, "ls-remote", "origin", "refs/heads/main").split()[0] == base,
        "A distribuição avançou",
    )
    if not config["auto"] or not (Path(config["state"]) / "enabled").is_file():
        print("Revisão pendente", review, release)
        return
    push(site, SITE, release, "main")
    wait_ci(SITE, "main", release)
    print("Publicado e verificado", name, n, release)


def sign(config, kind, source, dest):
    run(
        HERE,
        "pwsh.exe",
        "-NoProfile",
        "-NonInteractive",
        "-File",
        str(HERE / "Sign.ps1"),
        kind,
        str(source),
        str(dest),
    )


def clean_env():
    for key in list(os.environ):
        if key.startswith(("GIT_", "VSCODE_GIT_", "PYTHONPATH", "PYTHONHOME")):
            os.environ.pop(key)
    os.environ["GIT_TERMINAL_PROMPT"] = "0"
    os.environ["PYTHONUTF8"] = "1"


def enqueue(config, name):
    local = Path(config["root"]) / name
    if git(local, "branch", "--show-current") != BRANCH:
        return
    rev = git(local, "rev-parse", "HEAD")
    files = git(local, "diff", "--name-only", "HEAD^", "HEAD").splitlines()
    if not relevant(name, files):
        print("Sem alterações distribuíveis.")
        return
    require(
        len(git(local, "rev-list", "--parents", "-1", "HEAD").split()) == 2,
        "Merge excluído",
    )
    log = HERE / (name + "-" + rev + ".log")
    with log.open("ab") as out:
        subprocess.Popen(
            [sys.executable, "-IBu", str(HERE / "beta.py"), "worker", name, rev],
            cwd=HERE,
            stdin=subprocess.DEVNULL,
            stdout=out,
            stderr=out,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
    print("Beta em preparação:", log)


def worker(config, name, rev):
    import msvcrt

    os.environ["PATH"] = config["path"]
    os.environ.update(config["sdk"])
    sys.path.insert(0, str(HERE))
    with (HERE / "publish.lock").open("a+b") as lock:
        deadline = time.monotonic() + 7200
        while True:
            try:
                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
                break
            except OSError:
                require(time.monotonic() < deadline, "Publicador ocupado")
                time.sleep(3)
        require((HERE / "enabled").is_file(), "Automatização desligada")
        with tempfile.TemporaryDirectory(dir=HERE, ignore_cleanup_errors=True) as tmp:
            process(config, name, rev, Path(tmp))


if __name__ == "__main__":
    clean_env()
    args = argparse.ArgumentParser()
    args.add_argument("action", choices=["enqueue", "worker"])
    args.add_argument("name", choices=[APP, OS])
    args.add_argument("rev", nargs="?")
    a = args.parse_args()
    sys.stdout.reconfigure(errors="replace")
    settings = load(HERE / "config.json")
    if a.action == "enqueue":
        enqueue(settings, a.name)
    else:
        require(re.fullmatch("[a-f0-9]{40}", a.rev or ""), "Revisão inválida")
        worker(settings, a.name, a.rev)
