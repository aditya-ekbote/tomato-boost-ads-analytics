"""Offline check of candidate paths and contents. Never print matched values."""
from pathlib import Path
import json
import re
import subprocess
import tempfile

from dotenv import dotenv_values
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
REQUIRED = {
    ".env.example", ".gitignore", "frontend/home.html", "frontend/app.py",
    "backend/main.py", "reports/executive_readout.pdf", "reports/submission_report.pdf",
    "Start Tomato Boost.bat", "database/data_quality_summary.md", "datasets/questions.md",
}
PRIVATE = re.compile(
    r"(^|/)(\.venv[^/]*|\.deps|__pycache__|data/raw|data/processed|secrets)(/|$)"
    r"|(^|/)\.env($|\.)|\.duckdb|\.(log|key|pem|pfx|p12|sqlite|db|zip|parquet)$"
    r"|(^|/)(secrets\.toml|data_quality_report\.md|orders\.csv|ad_clicks\.csv)$|^datasets/.*\.csv$", re.I
)
PATTERNS = {
    "credential format": rb"AIza[\w-]{35}|gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[\w]{40,}|sk-[A-Za-z0-9_-]{30,}|AKIA[A-Z0-9]{16}|-----BEGIN [A-Z ]*PRIVATE KEY-----",
    "embedded login": rb"https?://[^/\s:@]+:[^\s/]+@",
    "local user path": rb"(?i)[a-z]:[\\/]+(?:Users|dev)[\\/]+|/(?:Users|home)/[a-z0-9_-]+/",
    "source identifier": rb"\b[OC][0-9]{7,}\b",
}


def candidates():
    # Use Git's actual ignore rules, including already tracked files after Day 15.
    with tempfile.TemporaryDirectory() as tmp:
        git = ["git"]
        if not (ROOT / ".git").exists():
            subprocess.run(["git", "init", "--bare", "-q", tmp], check=True)
            git += ["--git-dir", tmp, "--work-tree", str(ROOT)]
        raw = subprocess.check_output(git + [
            "ls-files", "-z", "--cached", "--others", "--exclude-per-directory=.gitignore"
        ], cwd=ROOT)
        return {name.decode() for name in raw.split(b"\0") if name}


def audit():
    files = candidates()
    problems = [(name, "required file missing") for name in REQUIRED - files]
    secrets = [value.encode() for key, value in dotenv_values(ROOT / ".env", interpolate=False).items()
               if value and len(value) >= 8 and re.search("KEY|TOKEN|SECRET|PASSWORD", key, re.I)]
    example = dotenv_values(ROOT / ".env.example", interpolate=False)
    if any(v and re.search("KEY|TOKEN|SECRET|PASSWORD", k, re.I) for k,v in example.items()):
        problems.append((".env.example", "nonempty credential"))
    total = 0
    for name in sorted(files):
        path = ROOT / name
        if name != ".env.example" and PRIVATE.search(name):
            problems.append((name, "private path"))
            continue
        if path.is_symlink() or not path.resolve().is_relative_to(ROOT) or not path.is_file():
            problems.append((name, "review link or missing file"))
            continue
        total += path.stat().st_size
        if path.stat().st_size > 10_000_000:
            problems.append((name, "review large file"))
            continue
        data = path.read_bytes()
        if path.suffix == ".pdf":
            data += "\n".join(p.extract_text() for p in PdfReader(path).pages).encode()
        if path.suffix == ".ipynb":
            nb = json.loads(data)
            if any(o.get("output_type") == "error" for c in nb["cells"] for o in c.get("outputs", [])):
                problems.append((name, "notebook error output"))
        if any(secret in data for secret in secrets):
            problems.append((name, "local credential found"))
        for label, pattern in PATTERNS.items():
            if re.search(pattern, data):
                problems.append((name, label))
    print(f"{len(files)} candidate files, {total/1e6:.2f} MB. {len(problems)} issues.")
    for name, reason in problems:
        print(name, reason)
    return bool(problems)


if __name__ == "__main__":
    raise SystemExit(audit())
