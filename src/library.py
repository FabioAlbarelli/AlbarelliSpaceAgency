"""Local files only. API identifiers never resolve arbitrary paths."""
import csv
from pathlib import Path
from hashlib import sha256

from .postflight import flights


def catalog(data):
    result, errors = [], []
    for path in sorted(data.glob("*.csv")):
        if path.is_symlink():
            continue
        try:
            for rows in flights([path]):
                if not all(rows[0].get(k) for k in ("utc", "mission", "vessel", "session")):
                    raise ValueError("Cabeçalho incompleto")
                result.append((path, rows))
        except (csv.Error, KeyError, ValueError, OSError, TypeError):
            errors.append(path.name)
    result.sort(key=lambda group: group[1][0]["utc"])
    # Only offer reconstructed flights for the segmented legacy collector.
    legacy = {path for path, rows in result if rows[0].get("version") == "0.1.0"}
    for rows in flights(legacy):
        ids = set(r["session"] for r in rows)
        if len(ids) > 1:
            label = data / f"{rows[0]['mission']}-grupo-{rows[0]['session'][:8]}.csv"
            result.insert(0, (label, rows))
    return result, errors


def key(path, suffix=""):
    return sha256((str(path)+suffix).encode()).hexdigest()[:20]


def series(data):
    groups, errors = catalog(data)
    result = {}
    for path, rows in groups:
        suffix = rows[0]["utc"]
        while key(path, suffix) in result:
            suffix += "+"
        result[key(path, suffix)] = (path, rows)
    return result, errors


def documents(root):
    files = [root/"README.md", root/"ROADMAP.md", root/"CHANGELOG.md"]
    for folder in ("missions", "missions/plans", "vehicles", "docs", "docs/architecture", "docs/operations", "memory", "entregas/Codex", "telemetry"):
        files.extend(sorted((root/folder).glob("*.md")))
    files.extend(sorted((root/"telemetry").glob("*.html")))
    return {key(p): p for p in files if p.is_file() and not p.is_symlink()}


def register(root: Path, details):
    data = root/"telemetry"
    data.mkdir(exist_ok=True)
    if details.vehicle:
        name = f"veiculo-{details.vehicle}-{details.revision}.md"
        title = f"{details.vehicle} — Rev. {details.revision}"
    else:
        name = details.mission + ".md"
        title = details.mission
        if (root/"missions"/name).exists():
            raise FileExistsError
    path = data/name
    with path.open("x", encoding="utf-8") as out:
        out.write(f"# {title}\n\n{details.mission}\n\n{details.description}\n")
    return key(path)
