"""Read only Santa 2026 metadata. Caller must treat all CLI output as private."""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

SLUG = "santa-2026"
PAGE_SIZE = 200
MAX_PAGES = 40
MAX_MATCHES = 8
COMMANDS = {
    "submission-limits": [SLUG, "--json"],
    "submissions": [SLUG, "--page-size", str(PAGE_SIZE), "--format",
                    "json(ref,status,publicScore)"],
    "leaderboard": [SLUG, "--show", "--page-size", str(PAGE_SIZE),
                    "--format", "json(teamId,teamName,score)"],
    "team-submissions": ["--format", "json(id)"],
}


def require(condition):
    if not condition:
        raise ValueError()


def natural(n):
    require(type(n) is int and 0 <= n < 10**12)
    return n


def score(value):
    # Decimal zeroes are permitted, but scientific notation, control codes,
    # fractional scores and unbounded text must never reach the log.
    s = str(value)
    require(re.fullmatch(r"(?:[0-9]{1,7}|[0-9]{1,3}(?:,[0-9]{3}){1,2})(?:\.0{1,12})?", s))
    n = int(s.split(".")[0].replace(",", ""))
    require(0 < n <= 4_096_000)
    return n


def label(value):
    # Team names are chosen by strangers. Keep only plain visible characters so
    # that a name can never form a workflow command or a second log line.
    s = re.sub(r"[^\w .,'&()+-]", "?", str(value or ""), flags=re.ASCII).strip()
    return s[:60] or "unnamed"


def without_notice(raw):
    # The CLI authenticates while it is being imported, before it reads -W, so
    # a newer Kaggle release puts exactly one notice line ahead of the output.
    return re.sub(r"\AWarning: Looks like you're using an outdated `kaggle` "
                  r"version [^\r\n]*(?:\r?\n|\Z)", "", raw)


def command(kind, arg=None):
    args = ["-W", "competitions", kind, *COMMANDS[kind]]
    if kind == "team-submissions":
        require(natural(arg) > 0)
        args.append(str(arg))
    elif kind == "leaderboard" and arg:
        require(re.fullmatch(r"[a-zA-Z0-9_+/=.:-]{1,4096}", arg))
        args.append("--page-token=" + arg)
    else:
        require(arg is None)
    return args


def query(home, token, kind, arg=None):
    cli = Path(sys.executable).with_name("kaggle")
    # No inherited config, GitHub credentials, workflow command channels or
    # repository working directory. No shell and no token in the argument list.
    result = subprocess.run(
        [str(cli), *command(kind, arg)], cwd=home, timeout=25, check=True,
        env={"HOME": home, "KAGGLE_API_TOKEN": token, "PATH": "/usr/bin:/bin",
             "LANG": "C.UTF-8", "PYTHONNOUSERSITE": "1"},
        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
    )
    return without_notice(result.stdout.decode("utf-8")).strip()


def limits(raw):
    # The official protobuf JSON serializer omits zero and false fields.
    obj = json.loads(raw)
    fields = {"numToday", "numTotal", "numAllowedNow", "limitedByTotal"}
    require(type(obj) is dict and set(obj) <= fields)
    require(type(obj.get("limitedByTotal", False)) is bool)
    used, total, left = [natural(obj.get(k, 0)) for k in
                         ("numToday", "numTotal", "numAllowedNow")]
    require(used <= total and left <= 100)
    return used, total, left


def rows(raw):
    if raw == "No submissions found":
        return []
    data = json.loads(raw)
    require(type(data) is list and len(data) <= PAGE_SIZE)
    return data


def history(raw):
    recent = rows(raw)
    completed = {}
    statuses = []
    for row in recent:
        state = row["status"].removeprefix("SubmissionStatus.")
        require(state in {"COMPLETE", "ERROR", "PENDING"})
        statuses.append(state)
        if state == "COMPLETE" and row.get("publicScore"):
            ref = natural(row["ref"])
            require(ref > 0)
            completed[ref] = score(row["publicScore"])
    return statuses, completed


def leaderboard(get):
    # The CLI emits a cursor line before the projected JSON page. On some
    # competitions the last cursor yields a final empty response.
    token = None
    seen = set()
    teams = set()
    board = []
    for _ in range(MAX_PAGES):
        try:
            raw = get("leaderboard", token)
            match = re.match(r"Next Page Token = ([^\r\n]+)\r?\n", raw)
            token = match[1] if match else None
            if match:
                raw = raw[match.end():]
            if raw in {"No results found", "[]"} and board and not token:
                return board, True
            page = rows(raw)
            require(page)
        except Exception:
            if len(board) < 4:
                raise
            print("Later leaderboard page unavailable")
            return board, False
        for entry in page:
            try:
                team = natural(entry["teamId"])
                points = score(entry["score"])
            except Exception:
                if len(board) < 4:
                    raise
                print("Unscored or malformed row")
                return board, False
            if not team or team in teams or (board and board[-1][2] > points):
                if len(board) < 4:
                    raise ValueError()
                print("Repeated team or unstable ordering")
                return board, False
            teams.add(team)
            board.append((len(board) + 1, team, points, label(entry.get("teamName"))))
        if not token:
            return board, True
        if token in seen:
            print("Pagination stopped at a repeated cursor")
            break
        seen.add(token)
    return board, False


def find_position(get, board, completed):
    # Neither a team name nor a score establishes ownership. Cross-check
    # a public submission ID against the authenticated account's history.
    if not completed:
        return None
    best = min(completed.values())
    candidates = [(i, team) for i, team, s, _ in board if s == best]
    for rank, team in candidates[:MAX_MATCHES]:
        for row in rows(get("team-submissions", team)):
            if completed.get(natural(row["id"])) == best:
                return rank, best
    return None


def report(get):
    stage = "team allowance"
    try:
        used, total, left = limits(get("submission-limits"))
        print(f"UTC submissions today {used} | valid total {total} | allowed now {left}")
        stage = "account history"
        states, completed = history(get("submissions"))
        print("Authenticated team queries succeeded")
        latest = states[0] if states else "NONE"
        print(f"Recent {len(states)} | latest {latest} | complete {states.count('COMPLETE')} "
              f"| pending {states.count('PENDING')} | errors {states.count('ERROR')}")
        stage = "public leaderboard"
        board, complete = leaderboard(get)
        print(f"Public teams read {len(board)} | last page reached {int(complete)}")
        print("Leading scores " + " ".join(str(n) for _, _, n, _ in board[:4]))
        when = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        print(f"Rank 1 {board[0][3]} | score {board[0][2]} | read {when}")
        stage = "rank cross-check"
        position = find_position(get, board, completed)
        if position:
            rank, points = position
            print(f"Verified team position {rank} | public score {points} "
                  f"| gap to leader {points - board[0][2]}")
        elif not total and not states:
            print("No submission history | no verified rank")
        else:
            print("Rank unconfirmed | no matching public submission ID in checked window")
        return 0
    except Exception as err:
        if isinstance(err, subprocess.CalledProcessError):
            print("CLI request failed")
        elif isinstance(err, subprocess.TimeoutExpired):
            print("CLI timed out")
        elif isinstance(err, json.JSONDecodeError):
            print("Unexpected response encoding")
        else:
            print("Metadata validation failed")
        # Never propagate CLI errors, HTTP bodies, pagination tokens, file
        # names, descriptions, submitted IDs, or exception representations.
        print("Check failed during " + stage)
        return 1


def main():
    os.umask(0o077)
    token = os.environ.pop("KAGGLE_API_TOKEN", "")
    if not token.strip():
        print("Missing Actions secret")
        return 1
    with tempfile.TemporaryDirectory() as home:
        return report(lambda kind, arg=None: query(home, token, kind, arg))


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        print("Runner setup failed")
        sys.exit(1)
