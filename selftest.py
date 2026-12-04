"""Offline check of the whole pipeline with a mock model and made-up records.
Needs no Ollama, no OpenAI key and no internet. Writes only to a temporary folder.

  python selftest.py
"""
import os
import random
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).parent


def fake_corpus(path, n, year, rng):
    products = ["WordPress plugin", "Linux kernel", "Apache server", "router firmware", "PDF reader"]
    bugs = ["stored XSS", "SQL injection", "buffer overflow", "path traversal", "CSRF"]
    import json
    with open(path, "w") as f:
        for i in range(n):
            score = rng.choice([4.3, 5.3, 6.1, 6.5, 7.5, 8.8, 9.8])
            f.write(json.dumps({
                "cve_id": f"CVE-{year}-{10000 + i}",
                "published": f"{year}-01-01",
                "description": f"The {rng.choice(products)} version {rng.randint(1, 9)}.{rng.randint(0, 9)} "
                               f"is vulnerable to {rng.choice(bugs)} via a crafted request.",
                "score": score,
                "severity": "HIGH" if score >= 7 else "MEDIUM",
                "cwes": ["CWE-79"],
            }) + "\n")


def main():
    rng = random.Random(0)
    with tempfile.TemporaryDirectory() as tmp:
        data = Path(tmp) / "data"
        data.mkdir()
        fake_corpus(data / "corpus_recent.jsonl", 400, 2025, rng)
        fake_corpus(data / "corpus_2021.jsonl", 100, 2021, rng)
        (data / "targets_recent.txt").write_text("\n".join(f"CVE-2025-{10000 + i}" for i in range(150)))
        (data / "targets_2021.txt").write_text("\n".join(f"CVE-2021-{10000 + i}" for i in range(50)))
        env = {**os.environ, "CVEBENCH_HOME": tmp}
        run = lambda *a: subprocess.run([sys.executable, *a], cwd=HERE, env=env, check=True)
        run("run_experiment.py", "--model", "mock", "--stage", "baseline", "--targets", "recent")
        run("run_experiment.py", "--model", "mock", "--stage", "baseline", "--targets", "2021")
        for c in ("clean", "semantic", "distractor", "freetext"):
            run("run_experiment.py", "--model", "mock", "--stage", "rag", "--condition", c)
        run("run_experiment.py", "--model", "mock", "--stage", "rag", "--condition", "clean")  # resume = no-op
        run("analyze.py")
        print((Path(tmp) / "results" / "tables" / "summary.md").read_text())
    print("SELFTEST PASSED")


if __name__ == "__main__":
    main()
