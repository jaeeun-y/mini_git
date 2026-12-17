"""명령 파싱, 출력 형식화, 대화형 REPL."""

import shlex

from .models import Commit
from .repository import Repository


def format_commit(item: Commit, branches: dict[str, str | None]) -> str:
    """커밋 메타데이터와 현재 해당 커밋을 가리키는 브랜치 이름을 형식화한다."""
    labels = [name for name, commit_hash in branches.items() if commit_hash == item.hash]
    label = ",".join(labels) if labels else "-"
    timestamp = item.timestamp.astimezone().strftime("%Y-%m-%d %H:%M:%S")
    return f"commit {item.hash} ({item.author}, {timestamp}) [{label}]\n    {item.message}"


def run_command(repo: Repository, line: str) -> tuple[bool, str]:
    """명령을 파싱하고 실행해 (REPL 계속 여부, 출력)을 반환하며 입력 오류를 처리한다."""
    try:
        args = shlex.split(line)
    except ValueError:
        return True, "Invalid args"
    if not args:
        return True, ""
    command = args.pop(0).casefold()
    if command in {"exit", "quit"}:
        return False, "Bye."
    try:
        if command == "init":
            if len(args) != 1:
                raise ValueError("Invalid args")
            repo.init(args[0])
            return True, f"Initialized repository.\nCurrent branch: main\nCurrent user: {repo.user}"
        if command == "help":
            return True, "INIT <user> | BRANCH <name> | SWITCH <name> | COMMIT <message> | LOG [--sort-by=date|author] | PATH <a> <b> | ANCESTORS <hash> | SEARCH <word> | SEARCH --author=<name> | EXIT"
        if command == "status":
            repo.require_initialized()
            assert repo.head is not None
            return True, f"Current branch: {repo.head}\nCurrent user: {repo.user}"
        if command == "commit":
            if len(args) != 1:
                raise ValueError("Invalid args")
            item = repo.commit(args[0])
            return True, f"[{repo.head} {item.hash}] {item.message}"
        if command == "branch":
            if len(args) != 1:
                raise ValueError("Invalid args")
            repo.branch(args[0])
            return True, f"Created branch: {args[0]}"
        if command == "switch":
            if len(args) != 1:
                raise ValueError("Invalid args")
            repo.switch(args[0])
            return True, f"Switched to branch: {args[0]}"
        if command == "log":
            sort_by = None
            if args:
                if len(args) != 1 or not args[0].startswith("--sort-by="):
                    raise ValueError("Invalid args")
                sort_by = args[0].split("=", 1)[1].casefold()
                if sort_by not in {"date", "author"}:
                    raise ValueError("Invalid args")
            commits = repo.log(sort_by)
            return True, "\n".join(format_commit(item, repo.branches) for item in commits) if commits else "No commits."
        if command == "path":
            if len(args) != 2:
                raise ValueError("Invalid args")
            path = repo.path(args[0], args[1])
            return True, "No path" if path is None else f"Path: {' -> '.join(path)}"
        if command == "ancestors":
            if len(args) != 1:
                raise ValueError("Invalid args")
            results = repo.ancestors(args[0])
            lines = [f"Ancestors of {args[0]} ({len(results)}):"]
            lines.extend(f"- {item.hash}: {item.message}" for item in (repo.commits[key] for key in results))
            return True, "\n".join(lines)
        if command == "search":
            if len(args) == 1 and args[0].startswith("--author="):
                query, by_author = args[0].split("=", 1)[1], True
            elif len(args) == 1:
                query, by_author = args[0], False
            else:
                raise ValueError("Invalid args")
            if not query:
                raise ValueError("Invalid args")
            results = repo.search(query, by_author)
            heading = f"Found {len(results)} commit{'' if len(results) == 1 else 's'}:"
            lines = [heading]
            lines.extend(f"- {item.hash}: {item.message}" for item in results)
            return True, "\n".join(lines)
        return True, f"Unknown command: {command}"
    except ValueError as error:
        return True, str(error)


def main() -> None:
    """EXIT, QUIT 또는 입력 종료(EOF)를 만날 때까지 프롬프트를 실행한다."""
    repo = Repository()
    while True:
        try:
            line = input("mini-git> ")
        except EOFError:
            print("Bye.")
            return
        keep_running, output = run_command(repo, line)
        if output:
            print(output)
        if not keep_running:
            return
