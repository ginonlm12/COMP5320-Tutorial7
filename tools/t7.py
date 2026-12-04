#!/usr/bin/env python3
"""Tutorial 7 submission packer (stdlib only).

Commands (run from the project root):
  python tools/t7.py init            snapshot src/ as the baseline (run BEFORE fixing any bug)
  python tools/t7.py pack            collect files, run checks, write submission.json
  python tools/t7.py pack --fast     same, but skip the mutation run
  python tools/t7.py watch           re-pack (fast) whenever a tracked file changes
  python tools/t7.py mutation        mutation testing of src/service/job_service.py: score and survivors
  python tools/t7.py mutation --show N   show what mutant #N changes
  python tools/t7.py diff            show what you changed in src/ since `init`

Submit exactly two files: submission.json and AI_LOG.md.
"""
import argparse, ast, difflib, hashlib, json, os, re, shutil, subprocess, sys, tempfile, time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path.cwd()
BASELINE = ROOT / ".t7" / "baseline.json"
OUT = ROOT / "submission.json"
TRACK_GLOBS = ["src/**/*.py", "tests/**/*.py", "reports/*.md", "pyproject.toml", ".importlinter", "Makefile", "AI_LOG.md"]
SKIP = {"__pycache__", ".venv", ".t7", ".git"}
# Windows consoles and subprocess pipes default to a legacy code page: force UTF-8 so no output can crash the tool.
_TEXT = {"encoding": "utf-8", "errors": "replace"}
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def tracked(globs=TRACK_GLOBS):
    seen = {}
    for g in globs:
        for p in ROOT.glob(g):
            if p.is_file() and not (SKIP & set(p.relative_to(ROOT).parts)):
                seen[p.relative_to(ROOT).as_posix()] = p
    return dict(sorted(seen.items()))


def read(p):
    return p.read_text(encoding="utf-8", errors="replace")


def run(cmd, timeout=900):
    try:
        r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=timeout, **_TEXT)
        return r.returncode, (r.stdout + r.stderr)
    except FileNotFoundError:
        return None, f"command not found: {cmd[0]}"
    except subprocess.TimeoutExpired:
        return None, f"timeout after {timeout}s: {' '.join(cmd)}"


def counts(output):
    n = lambda w: int(m.group(1)) if (m := re.search(rf"(\d+) {w}", output)) else 0
    return {"passed": n("passed"), "failed": n("failed"), "errors": n("error")}


def hand_written():
    found = []
    for rel, p in tracked(["tests/**/*.py"]).items():
        lines = read(p).splitlines()
        for i, line in enumerate(lines):
            if re.match(r"\s*#\s*HAND-WRITTEN", line):
                name = next((re.match(r"\s*def (test_\w+)", l).group(1)
                             for l in lines[i:i + 6] if re.match(r"\s*def test_", l)), None)
                found.append({"file": rel, "test": name,
                              "targets": line.split("HAND-WRITTEN", 1)[1].strip(" :#-")})
    return found


MUT_TARGET = "src/service/job_service.py"
MUT_JSON = ROOT / ".t7" / "mutation.json"
_SWAP = {ast.GtE: ast.Gt, ast.Gt: ast.GtE, ast.LtE: ast.Lt, ast.Lt: ast.LtE, ast.Eq: ast.NotEq, ast.NotEq: ast.Eq,
         ast.Is: ast.IsNot, ast.IsNot: ast.Is, ast.In: ast.NotIn, ast.NotIn: ast.In}
_BIN = {ast.Add: ast.Sub, ast.Sub: ast.Add, ast.Mult: ast.Div, ast.Div: ast.Mult}


class _Mutator(ast.NodeTransformer):
    """Walks the module in source order. Counts every place a mutation is possible; applies only number `target`."""

    def __init__(self, target=None):
        self.target, self.n, self.sites, self.hit = target, 0, [], None

    def _site(self, node, desc, repl):
        """Register a possible mutation; `repl` is the source text that replaces `node` in the mutant."""
        self.n += 1
        self.sites.append((self.n, getattr(node, "lineno", 0), desc))
        if self.n == self.target:
            self.hit = (node, repl() if callable(repl) else repl)
            return True
        return False

    def _docstrings(self, node):
        for n in ast.walk(node):
            if isinstance(n, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and n.body:
                first = n.body[0]
                if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant) and isinstance(first.value.value, str):
                    first._t7_doc = True

    def run(self, tree):
        self._docstrings(tree)
        return self.visit(tree)

    def visit_Expr(self, node):
        if getattr(node, "_t7_doc", False):
            return node
        if isinstance(node.value, ast.Call) and self._site(node, f"delete the call `{ast.unparse(node.value)[:60]}`", "pass"):
            return ast.copy_location(ast.Pass(), node)
        return self.generic_visit(node)

    def visit_Return(self, node):
        if node.value is not None and not (isinstance(node.value, ast.Constant) and node.value.value is None):
            if self._site(node, f"`return {ast.unparse(node.value)[:50]}` -> `return None`", "return None"):
                return ast.copy_location(ast.Return(value=ast.Constant(None)), node)
        return self.generic_visit(node)

    def visit_Compare(self, node):
        for i, op in enumerate(node.ops):
            new = _SWAP.get(type(op))
            if new:
                after = ast.unparse(ast.Compare(node.left, [new() if j == i else o for j, o in enumerate(node.ops)], node.comparators))
                if self._site(node, f"`{ast.unparse(node)}` -> `{after}`", after):
                    node.ops[i] = new()
                    return node
        return self.generic_visit(node)

    def visit_UnaryOp(self, node):
        if isinstance(node.op, ast.Not) and self._site(node, f"`{ast.unparse(node)}` -> `{ast.unparse(node.operand)}`", lambda: ast.unparse(node.operand)):
            return node.operand
        return self.generic_visit(node)

    def visit_BoolOp(self, node):
        swapped = ast.BoolOp(ast.Or() if isinstance(node.op, ast.And) else ast.And(), node.values)
        if self._site(node, f"`{type(node.op).__name__.lower()}` -> `{'or' if isinstance(node.op, ast.And) else 'and'}`",
                      lambda: "(" + ast.unparse(swapped) + ")"):
            return swapped
        return self.generic_visit(node)

    def visit_BinOp(self, node):
        new = _BIN.get(type(node.op))
        swapped = ast.BinOp(node.left, new(), node.right) if new else None
        if new and self._site(node, f"`{ast.unparse(node)}` -> `{ast.unparse(swapped)}`", lambda: "(" + ast.unparse(swapped) + ")"):
            return swapped
        return self.generic_visit(node)

    def visit_Constant(self, node):
        v = node.value
        if isinstance(v, bool) or v is None:
            return node
        if isinstance(v, int) and self._site(node, f"`{v}` -> `{v + 1}`", str(v + 1)):
            return ast.copy_location(ast.Constant(v + 1), node)
        if isinstance(v, str) and self._site(node, f"string {v[:40]!r} -> None", "None"):
            return ast.copy_location(ast.Constant(None), node)
        return node

    def visit_JoinedStr(self, node):
        if self._site(node, f"f-string `{ast.unparse(node)[:50]}` -> None", "None"):
            return ast.copy_location(ast.Constant(None), node)
        return node  # do not mutate the pieces inside an f-string


def mutants(source):
    """[(id, line, description)] for every mutant of `source`, in source order."""
    m = _Mutator()
    m.run(ast.parse(source))
    return m.sites


def mutant_source(source, k):
    """The original source with only mutant k's text replaced: formatting and line numbers stay the same."""
    m = _Mutator(k)
    m.run(ast.parse(source))
    node, repl = m.hit
    lines = source.splitlines(keepends=True)
    first, last = lines[node.lineno - 1].encode(), lines[node.end_lineno - 1].encode()  # col offsets are UTF-8 bytes
    head, tail = first[:node.col_offset].decode(), last[node.end_col_offset:].decode()
    out = "".join(lines[:node.lineno - 1]) + head + repl + tail + "".join(lines[node.end_lineno:])
    ast.parse(out)  # a mutant must still be valid Python
    return out


def mutant_diff(source, k):
    a = source.splitlines()
    b = mutant_source(source, k).splitlines()
    return "\n".join(difflib.unified_diff(a, b, f"original/{MUT_TARGET}", f"mutant_{k}/{MUT_TARGET}", lineterm="", n=2))


def _pytest(cwd, timeout):
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1")
    try:
        r = subprocess.run([sys.executable, "-m", "pytest", "-x", "-q", "-p", "no:randomly", "-p", "no:cacheprovider", "tests"],
                           cwd=cwd, capture_output=True, text=True, timeout=timeout, env=env, **_TEXT)
        return r.returncode, r.stdout + r.stderr
    except subprocess.TimeoutExpired:
        return "timeout", ""


def run_mutation(verbose=True):
    """Mutation testing of MUT_TARGET on a temporary copy of the project (the working tree is never changed)."""
    target = ROOT / MUT_TARGET
    source = target.read_text(encoding="utf-8")
    sites = mutants(source)
    tmp = Path(tempfile.mkdtemp(prefix="t7mut_"))
    try:
        for part in ("src", "tests"):
            shutil.copytree(ROOT / part, tmp / part, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
        shutil.copy2(ROOT / "pyproject.toml", tmp / "pyproject.toml")
        t0 = time.time()
        code, out = _pytest(tmp, 300)
        if code != 0:
            return {"ok": False, "error": "your tests must all pass before mutation testing; fix or finish them first",
                    "detail": out[-2000:]}
        limit = max(30, 10 * (time.time() - t0))  # a mutant that hangs counts as killed (timeout)
        results = []
        for k, line, desc in sites:
            (tmp / MUT_TARGET).write_text(mutant_source(source, k), encoding="utf-8")
            code, _ = _pytest(tmp, limit)
            status = "SURVIVED" if code == 0 else "KILLED"  # any failure, error or timeout kills the mutant
            results.append({"id": k, "line": line, "change": desc, "status": status})
            if verbose:
                print(f"  #{k:<3} line {line:<4} {status:<8} {desc}", flush=True)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    killed = sum(r["status"] == "KILLED" for r in results)
    total = len(results)
    summary = {"ok": True, "target": MUT_TARGET, "total": total, "killed": killed, "survived": total - killed,
               "score_pct": round(100 * killed / total, 1) if total else None, "mutants": results,
               "ran_at": datetime.now(timezone.utc).isoformat()}
    MUT_JSON.parent.mkdir(exist_ok=True)
    MUT_JSON.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


def mutation():
    """Used by `pack`: run the mutation tool and keep only the summary."""
    s = run_mutation(verbose=False)
    if not s.get("ok"):
        return {"ran": True, "score_pct": None, "note": s.get("error")}
    return {"ran": True, "score_pct": s["score_pct"], "killed": s["killed"], "total": s["total"],
            "survivors": [m["id"] for m in s["mutants"] if m["status"] == "SURVIVED"], "note": None}


def evidence(fast):
    ev = {}
    code, out = run([sys.executable, "-m", "pytest", "-q", "-x", "--no-header", "-p", "no:cacheprovider"])
    ev["pytest_all"] = {"exit_code": code, **counts(out)}
    cov_json = ROOT / ".t7" / "cov.json"
    cov_json.parent.mkdir(exist_ok=True)
    code, out = run([sys.executable, "-m", "pytest", "-q", "--no-header", "--cov=src/service",
                     "--cov-branch", f"--cov-report=json:{cov_json}"])
    try:
        ev["branch_coverage_pct"] = round(json.loads(cov_json.read_text(encoding="utf-8"))["totals"]["percent_covered"], 1)
    except Exception:
        ev["branch_coverage_pct"] = None
    conc = ROOT / "tests" / "test_concurrency.py"
    if conc.exists():
        ev["race_test"] = counts(run([sys.executable, "-m", "pytest", "-q", "--no-header", str(conc)])[1])
    if (ROOT / ".importlinter").exists():
        ev["import_linter_ok"] = run(["lint-imports"], 120)[0] == 0
    ev["mutation"] = {"ran": False, "note": "skipped (--fast)"} if fast else mutation()
    return ev


LOG_MARK = "<!-- t7-log-hash:"


def log_body(text):
    """AI_LOG.md without the hidden hash line at its end."""
    lines = text.rstrip("\n").split("\n")
    if lines and lines[-1].startswith(LOG_MARK):
        lines = lines[:-1]
    return "\n".join(lines).rstrip("\n") + "\n"


def stamp_log():
    """Write a hidden hash line (an HTML comment, invisible when rendered) at the end of AI_LOG.md."""
    p = ROOT / "AI_LOG.md"
    if not p.exists():
        return None
    body = log_body(read(p))
    h = hashlib.sha256(body.encode()).hexdigest()
    p.write_text(body + f"\n{LOG_MARK} {h} (written by tools/t7.py pack, you can ignore this line) -->\n", encoding="utf-8", newline="\n")
    return h


def ai_log_info():
    p = ROOT / "AI_LOG.md"
    if not p.exists():
        return {"exists": False, "rows": 0}
    rows = [l for l in read(p).splitlines() if l.startswith("|") and not re.match(r"^\|[\s\-|:]+\|$", l)]
    return {"exists": True, "rows": max(len(rows) - 1, 0)}  # minus header row


def cmd_init(args):
    if BASELINE.exists() and not args.force:
        sys.exit(f"baseline exists ({BASELINE}); use --force to overwrite")
    snap = {rel: read(p) for rel, p in tracked(["src/**/*.py"]).items()}
    BASELINE.parent.mkdir(exist_ok=True)
    tmpl = {rel: read(p) for rel, p in tracked(["reports/*.md", "AI_LOG.md"]).items()}
    BASELINE.write_text(json.dumps({"taken_at": datetime.now(timezone.utc).isoformat(), "files": snap,
                                    "templates": tmpl}, indent=2), encoding="utf-8")
    print(f"baseline saved: {len(snap)} files in {BASELINE}")


def cmd_pack(args, fast=None):
    fast = args.fast if fast is None else fast
    files = {rel: read(p) for rel, p in tracked().items() if rel != "AI_LOG.md"}
    base = json.loads(BASELINE.read_text(encoding="utf-8")) if BASELINE.exists() else None
    sub = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "files": files,
        "file_sha256": {r: hashlib.sha256(c.encode()).hexdigest() for r, c in files.items()},
        "baseline": base["files"] if base else None,
        "baseline_taken_at": base["taken_at"] if base else None,
        "templates": base.get("templates", {}) if base else {},
        "hand_written_tests": hand_written(),
        "ai_log": {**ai_log_info(), "sha256": stamp_log()},
        "evidence": evidence(fast),
    }
    warn = []
    if not base: warn.append("no baseline: run `init` BEFORE fixing bugs, or 'test fails first' cannot be graded")
    if not sub["ai_log"]["exists"]: warn.append("AI_LOG.md missing (total score capped at 60%)")
    if len(sub["hand_written_tests"]) < 4: warn.append(f"only {len(sub['hand_written_tests'])} HAND-WRITTEN tests (need 4)")
    tests = sub["evidence"].get("pytest_all", {})
    if tests.get("exit_code") != 0:
        warn.append("tests are FAILING (or did not run): fix them before submitting; the grader re-runs every test")
    mut = sub["evidence"].get("mutation", {})
    if mut.get("ran") and mut.get("score_pct") is None:
        warn.append(f"mutation testing did not run: {mut.get('note')}")
    sub["warnings"] = warn
    OUT.write_text(json.dumps(sub, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"wrote {OUT.name}: {len(files)} files, {len(sub['hand_written_tests'])} hand-written tests")
    if fast:
        print("NOTE: --fast skipped mutation testing; run `pack` without --fast before you submit")
    for w in warn:
        print("WARNING:", w)
    if warn:
        print("NOT READY: fix the warnings above, then run pack again")
    elif fast:
        print("Packed for a quick check only. Before submitting, run pack without --fast")
    else:
        print("Ready to submit: submission.json and AI_LOG.md")


def cmd_mutation(args):
    """Run the built-in mutation tool (works on Windows, macOS and Linux), or show one mutant with --show N."""
    source = (ROOT / MUT_TARGET).read_text(encoding="utf-8")
    if args.show is not None:
        ids = [k for k, _, _ in mutants(source)]
        if args.show not in ids:
            sys.exit(f"no mutant #{args.show}: mutants are numbered 1 to {len(ids)}")
        print(mutant_diff(source, args.show))
        return
    print(f"Mutation testing {MUT_TARGET}: {len(mutants(source))} mutants")
    s = run_mutation(verbose=True)
    if not s.get("ok"):
        print(s["detail"])
        sys.exit("ERROR: " + s["error"])
    print(f"\nkilled {s['killed']} / survived {s['survived']} / total {s['total']}"
          f"  ->  mutation score {s['score_pct']}%  (gate: 90%)")
    surv = [m for m in s["mutants"] if m["status"] == "SURVIVED"]
    if surv:
        print("Surviving mutants (see one with: uv run python tools/t7.py mutation --show N):")
        for m in surv:
            print(f"  #{m['id']:<3} line {m['line']:<4} {m['change']}")


def cmd_diff(args):
    """Show what you changed in src/ since `init` (the baseline), as a unified diff."""
    import difflib
    if not BASELINE.exists():
        sys.exit("no baseline: run `init` first (before changing anything)")
    base = json.loads(BASELINE.read_text(encoding="utf-8"))["files"]
    now = {rel: read(p) for rel, p in tracked(["src/**/*.py"]).items()}
    shown = False
    for rel in sorted(set(base) | set(now)):
        d = list(difflib.unified_diff(base.get(rel, "").splitlines(), now.get(rel, "").splitlines(),
                                      f"baseline/{rel}", f"now/{rel}", lineterm="", n=2))
        if d:
            shown = True
            print("\n".join(d))
    if not shown:
        print("no changes in src/ since init")


def cmd_watch(args):
    print("watching tracked files; Ctrl+C to stop (fast packs only, run `pack` before submitting)")
    last = None
    while True:
        state = {r: p.stat().st_mtime for r, p in tracked().items()}
        if state != last:
            if last is not None:
                cmd_pack(args, fast=True)
            last = state
        time.sleep(5)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    i = sp.add_parser("init"); i.add_argument("--force", action="store_true"); i.set_defaults(f=cmd_init)
    k = sp.add_parser("pack"); k.add_argument("--fast", action="store_true"); k.set_defaults(f=cmd_pack)
    w = sp.add_parser("watch"); w.set_defaults(f=cmd_watch)
    m = sp.add_parser("mutation"); m.add_argument("--show", type=int, metavar="N"); m.set_defaults(f=cmd_mutation)
    d = sp.add_parser("diff"); d.set_defaults(f=cmd_diff)
    a = ap.parse_args()
    a.f(a)
