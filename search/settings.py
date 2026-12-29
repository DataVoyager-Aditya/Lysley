"""Reads our secret, the key for Sarvam, from search/.env.

A .env file is a plain text file with lines like NAME=value. It stays on this computer: .gitignore
keeps it out of Git, and nothing in this project ever prints what is in it.
"""

import os
from pathlib import Path

ENV_FILE = Path(__file__).resolve().parent / ".env"
DATA_DIR = Path(os.environ.get("LYSLEY_DATA_DIR") or ENV_FILE.parent / "data")


def secret(name, file=ENV_FILE):
    """One secret, or None if it isn't set. A server's own settings win over the .env file."""
    found = os.environ.get(name) or _read(file).get(name) or ""
    # Copying a key can bring along spaces, quotes or invisible characters. No key contains those.
    return "".join(c for c in found if c.isascii() and c.isprintable() and c not in " \"'") or None


def api_keys(name):
    """Return the configured keys in priority order, skipping empty or duplicate keys."""
    return tuple(dict.fromkeys(key for key in (secret(name), secret(f"{name}_BACKUP")) if key))


def why_missing(name, file=ENV_FILE):
    """What to tell someone when a secret isn't set."""
    wrong = Path(f"{file}.txt")  # Notepad likes to add .txt, and the Explorer hides it
    if wrong.exists() and not file.exists():
        return (f"Your file is called {wrong.name}, even if the Explorer doesn't show the end. This command renames it: "
                f"Move-Item search/{wrong.name} search/{file.name}")
    if _read(wrong).get(name):
        return f"The {name}= line is in {wrong.name}, but the program reads {file.name}. Copy the line over."
    if file.exists():
        return f"The {name}= line in {file.name} is empty or missing. Paste the key after the = and save the file."
    return f"There is no {file.name} file yet. README.md shows how to make one."


def _read(file):
    if not file.exists():
        return {}
    raw = file.read_bytes()
    # Windows programs save text files in different ways, and mark which one in the first bytes.
    text = raw.decode("utf-16" if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig", errors="replace")
    secrets = {}
    for line in text.splitlines():
        name, equals, value = line.partition("=")
        if equals and not line.lstrip().startswith("#"):
            secrets[name.strip()] = value
    return secrets
