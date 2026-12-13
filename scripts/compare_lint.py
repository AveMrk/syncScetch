import argparse
import json
import sys
from collections import Counter
from pathlib import Path


def load_json(path: Path):
    if not path.exists():
        print(f"Не найден отчёт: {path}")
        sys.exit(2)

    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        print(f"Некорректный JSON в {path}: {error}")
        sys.exit(2)


def normalize_path(value: str, root: Path) -> str:
    path = Path(value)
    root = root.resolve()

    if path.is_absolute():
        path = path.resolve()
    else:
        path = (root / path).resolve()

    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()

def pylint_findings(path: Path, root: Path):
    findings = []

    for item in load_json(path):
        findings.append((
            normalize_path(item.get("path", ""), root),
            item.get("message-id") or item.get("symbol", ""),
            item.get("message", "").strip(),
        ))

    return Counter(findings)

def eslint_findings(path: Path, root: Path):
    findings = []

    for file_result in load_json(path):
        file_path = normalize_path(file_result.get("filePath", ""), root)

        for message in file_result.get("messages", []):
            rule = message.get("ruleId") or "fatal"

            # messageId — стабильный идентификатор ошибки.
            # Если его нет, используем только первую строку сообщения,
            # исключая абсолютные пути и фрагменты исходного кода.
            message_id = (
                message.get("messageId")
                or message.get("message", "").splitlines()[0].strip()
            )

            findings.append((
                file_path,
                rule,
                message_id,
            ))

    return Counter(findings)

def compare(name, baseline, current):
    added = current - baseline

    if not added:
        print(f"OK: {name} — новых замечаний нет.")
        return True

    print(f"\nОШИБКА: {name} — обнаружены новые замечания:")

    for (file_path, rule, message), count in added.items():
        print(f"  {file_path} [{rule}] — {message} (новых: {count})")

    return False


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--current", type=Path, required=True)
    args = parser.parse_args()

    baseline_root = args.baseline.parent
    current_root = args.current.parent

    checks = [
        (
            "Pylint",
            pylint_findings(
                args.baseline / "pylint.json", baseline_root
            ),
            pylint_findings(
                args.current / "pylint.json", current_root
            ),
        ),
        (
            "ESLint",
            eslint_findings(
                args.baseline / "eslint.json", baseline_root
            ),
            eslint_findings(
                args.current / "eslint.json", current_root
            ),
        ),
    ]

    results = [
        compare(name, baseline, current)
        for name, baseline, current in checks
    ]

    if not all(results):
        sys.exit(1)


if __name__ == "__main__":
    main()