"""Verifier Agent -- meta-agent #3 of 3. Automated checks before any human sees the code."""
import ast
import json
import pathlib

ROOT = pathlib.Path(__file__).parent.parent
PROPOSALS_DIR = ROOT / "agents" / "proposals"
REPORT_FILE = ROOT / "data" / "verifier_report.json"

DANGEROUS_CALLS = {"eval", "exec", "system", "compile", "popen"}
RISKY_PATTERNS = ["shell=True", "pickle.loads", "subprocess.Popen"]


def _check_syntax(code: str) -> list:
    try:
        ast.parse(code)
        return []
    except SyntaxError as e:
        return [f"Syntax error: {e}"]


def _check_dangerous_calls(code: str) -> list:
    issues = []
    tree = ast.parse(code)
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            name = getattr(node.func, "id", None) or getattr(node.func, "attr", None)
            if name and name.lower() in DANGEROUS_CALLS:
                issues.append(f"Uses disallowed call: {name}")
    for pattern in RISKY_PATTERNS:
        if pattern in code:
            issues.append(f"Contains risky pattern: {pattern}")
    return issues


def _check_no_hardcoded_secrets(code: str) -> list:
    issues = []
    for line in code.splitlines():
        low = line.strip().lower()
        if (("api_key" in low or "token" in low or "secret" in low or "password" in low)
                and "=" in low and '"' in line and "os.environ" not in line):
            issues.append(f"Possible hardcoded secret: {line.strip()[:80]}")
    return issues


def verify_all_proposals() -> dict:
    results = {}
    if not PROPOSALS_DIR.exists():
        print("[verifier_agent] no proposals directory")
        return results
    for file in sorted(PROPOSALS_DIR.glob("*.py")):
        code = file.read_text()
        issues = _check_syntax(code)
        if not issues:
            issues += _check_dangerous_calls(code)
        issues += _check_no_hardcoded_secrets(code)
        results[file.name] = issues if issues else ["PASSED -- no issues found"]
        print(f"[verifier_agent] {file.name}: {results[file.name]}")
    REPORT_FILE.write_text(json.dumps(results, indent=2))
    return results


if __name__ == "__main__":
    verify_all_proposals()
