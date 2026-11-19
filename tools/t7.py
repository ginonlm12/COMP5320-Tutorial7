#!/usr/bin/env python3
"""Tutorial 7 submission packer (stdlib only).

Commands (run from the project root):
  python tools/t7.py init            snapshot src/ as the baseline (run BEFORE fixing any bug)
  python tools/t7.py pack            collect files, run checks, write submission.json
  python tools/t7.py pack --fast     same, but skip mutmut (slow)
  python tools/t7.py watch           re-pack (fast) whenever a tracked file changes
  python tools/t7.py mutation        clean mutation run, prints the mutation score and the survivors
  python tools/t7.py diff            show what you changed in src/ since `init`

Submit exactly two files: submission.json and AI_LOG.md.
"""
import argparse, hashlib, json, re, shutil, subprocess, sys, time, xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path.cwd()
BASELINE = ROOT / ".t7" / "baseline.json"
OUT = ROOT / "submission.json"
TRACK_GLOBS = ["src/**/*.py", "tests/**/*.py", "reports/*.md", "pyproject.toml", ".importlinter", "Makefile", "AI_LOG.md"]
SKIP = {"__pycache__", ".venv", ".t7", ".git", ".mutmut-cache", "mutants"}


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
        r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=timeout)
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


def mutation():
    code, _ = run([sys.executable, "-m", "mutmut", "--version"], 30)
    if code is None or code != 0:
        return {"ran": False, "note": "mutmut not available"}
    run([sys.executable, "-m", "mutmut", "run"], 1800)
    res = run([sys.executable, "-m", "mutmut", "results"], 60)[1]
    run([sys.executable, "-m", "mutmut", "export-cicd-stats"], 60)
    score = None
    try:
        st = json.loads((ROOT / "mutants" / "mutmut-cicd-stats.json").read_text())
        score = round(100 * st["killed"] / st["total"], 1) if st["total"] else None
    except Exception:
        pass
    return {"ran": True, "score_pct": score, "raw_results": res[-4000:],
            "note": None if score is not None else "score not parseable; grader must re-run mutmut"}


def evidence(fast):
    ev = {}
    code, out = run([sys.executable, "-m", "pytest", "-q", "-x", "--no-header", "-p", "no:cacheprovider"])
    ev["pytest_all"] = {"exit_code": code, **counts(out)}
    cov_json = ROOT / ".t7" / "cov.json"
    cov_json.parent.mkdir(exist_ok=True)
    code, out = run([sys.executable, "-m", "pytest", "-q", "--no-header", "--cov=src/service",
                     "--cov-branch", f"--cov-report=json:{cov_json}"])
    try:
        ev["branch_coverage_pct"] = round(json.loads(cov_json.read_text())["totals"]["percent_covered"], 1)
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
    p.write_text(body + f"\n{LOG_MARK} {h} (written by tools/t7.py pack, you can ignore this line) -->\n", encoding="utf-8")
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
                                    "templates": tmpl}, indent=2))
    print(f"baseline saved: {len(snap)} files in {BASELINE}")


def cmd_pack(args, fast=None):
    fast = args.fast if fast is None else fast
    files = {rel: read(p) for rel, p in tracked().items() if rel != "AI_LOG.md"}
    base = json.loads(BASELINE.read_text()) if BASELINE.exists() else None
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
    sub["warnings"] = warn
    OUT.write_text(json.dumps(sub, indent=2, ensure_ascii=False))
    print(f"wrote {OUT.name}: {len(files)} files, {len(sub['hand_written_tests'])} hand-written tests")
    for w in warn: print("WARNING:", w)


def cmd_mutation(args):
    """Clean mutation run: mutmut only re-tests mutants whose source changed, so delete its cache first."""
    shutil.rmtree(ROOT / "mutants", ignore_errors=True)
    code, out = run([sys.executable, "-m", "mutmut", "run"], 1800)
    if code is None:
        sys.exit(out)
    run([sys.executable, "-m", "mutmut", "export-cicd-stats"], 60)
    try:
        st = json.loads((ROOT / "mutants" / "mutmut-cicd-stats.json").read_text())
    except Exception:
        sys.exit("mutmut ran but no stats were produced; run `uv run mutmut results` to see what happened")
    total = st["total"] or 1
    print(f"killed {st['killed']} / survived {st['survived']} / total {st['total']}"
          f"  ->  mutation score {100 * st['killed'] / total:.1f}%  (gate: 80%)")
    survivors = [l.strip().split(":")[0] for l in run([sys.executable, "-m", "mutmut", "results"], 60)[1].splitlines() if "survived" in l]
    if survivors:
        print("surviving mutants (use the full name with `uv run mutmut show <name>`):")
        for name in survivors:
            print("  ", name)


def cmd_diff(args):
    """Show what you changed in src/ since `init` (the baseline), as a unified diff."""
    import difflib
    if not BASELINE.exists():
        sys.exit("no baseline: run `init` first (before changing anything)")
    base = json.loads(BASELINE.read_text())["files"]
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
    m = sp.add_parser("mutation"); m.set_defaults(f=cmd_mutation)
    d = sp.add_parser("diff"); d.set_defaults(f=cmd_diff)
    a = ap.parse_args()
    a.f(a)
