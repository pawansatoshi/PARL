"""Read only Santa 2026 metadata. Caller must treat all CLI output as private."""
import csv
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import zipfile

SLUG = "santa-2026"
PAGE_SIZE = 200
MAX_PAGES = 40
MAX_MATCHES = 8
COMMANDS = {
    "submission-limits": [SLUG, "--json"],
    "submissions": [SLUG, "--page-size", str(PAGE_SIZE), "--format",
                    "json(ref,status,publicScore)"],
    "leaderboard": [SLUG, "--show", "--page-size", str(PAGE_SIZE),
                    "--format", "json(teamId,score)"],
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


def command(kind, arg=None):
    if kind == "ranked-csv":
        require(arg is None)
        return ["-W", "competitions", "leaderboard", SLUG, "--download", "--quiet", "--path", "."]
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
    if kind == "ranked-csv":
        # This is the public competition leaderboard only. Read it in memory
        # without extracting any paths or returning user-controlled strings.
        return read_archive(Path(home) / (SLUG + ".zip"))
    return result.stdout.decode("utf-8").strip()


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


def read_archive(path):
    with zipfile.ZipFile(path) as z:
        candidates = [x for x in z.infolist() if x.filename.lower().endswith(".csv")]
        require(len(candidates) == 1 and candidates[0].file_size <= 32 * 1024**2)
        src = io.StringIO(z.read(candidates[0]).decode("utf-8-sig"), newline="")
    data = csv.DictReader(src)
    fields = {f.replace(" ", "").lower(): f for f in data.fieldnames}
    if not {"rank", "teamid", "score"} <= fields.keys():
        print("Export has no ranked schema")
        raise ValueError()
    ranked = []
    seen = set()
    for row in data:
        rank = natural(int(row[fields["rank"]]))
        team = natural(int(row[fields["teamid"]]))
        require(rank and team and team not in seen)
        ranked.append((rank, team, score(row[fields["score"]])))
        seen.add(team)
    ranked.sort(key=lambda r: r[0])
    require(ranked)
    # Kaggle may give equal rank to teams that tied. Preserve the rank field.
    for i, (rank, _, points) in enumerate(ranked):
        tied = i and ranked[i-1][2] == points and ranked[i-1][0] == rank
        require((rank == i+1 or tied) and (i == 0 or points >= ranked[i-1][2]))
    return ranked


def leaderboard(get):
    try:
        return get("ranked-csv"), True
    except subprocess.SubprocessError:
        print("Rank export unavailable")
    except (FileNotFoundError, zipfile.BadZipFile):
        print("Rank archive unavailable")
    except Exception:
        print("Rank export validation failed")
    print("Using leaderboard view")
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
            if raw == "No results found" and board:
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
            board.append((len(board)+1, team, points))
        if not token:
            return board, True
        if token in seen:
            print("Pagination stopped repeating cursor")
            break
        seen.add(token)
    return board, False


def find_position(get, board, completed):
    # Neither a team name nor a score establishes ownership. Cross-check
    # a public submission ID against the authenticated account's history.
    if not completed:
        return None
    best = min(completed.values())
    candidates = [(i, team) for i, team, s in board if s == best]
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
        print("Leading scores " + " ".join(str(n) for _, _, n in board[:4]))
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
