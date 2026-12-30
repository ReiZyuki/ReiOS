
from __future__ import annotations

import fnmatch
import os
import random
import shutil
import string
import zipfile
from pathlib import Path


class ReiOSError(Exception):
    """Raised when a ReiOS file operation cannot be completed."""


def _path(value) -> Path:
    return Path(os.path.expanduser(str(value))).resolve()


def _safe_name(length: int) -> str:
    if length < 1:
        raise ReiOSError("Random filename length must be at least 1.")

    alphabet = string.ascii_letters + string.digits
    return "".join(
        random.SystemRandom().choice(alphabet)
        for _ in range(length)
    )


_REIOS_HELP = """\
╔══════════════════════════════════════╗
║              ReiOS v0.5.0            ║
║       Python File Management         ║
╚══════════════════════════════════════╝

CREATE
  ro.create.file("hello.txt")
  ro.create.folder("MyFolder")

FILE OPERATIONS
  ro.read("file")
  ro.write("file":"content")
  ro.delete("file")
  ro.copy("source":"destination")
  ro.move("source":"destination")
  ro.rename("old":"new")
  ro.random("old.txt":"6txt")
  ro.ver("file.txt":"variable")
  ro.newline("content":"file.txt")
  ro.readline("12":"file.txt")

FILE INFORMATION
  ro.info("file")
  ro.size("file")
  ro.extension("file")
  ro.exists("file")

SEARCH & LISTING
  ro.search("*.txt")
  ro.list(".")
  ro.filter("txt":"folder/")

FOLDERS
  ro.folder.create("name")
  ro.folder.delete("name")
  ro.folder.rename("old":"new")
  ro.folder.list(".")

BULK
  ro.all.size("folder/")
  ro.all.random("folder/":"6txt")
  ro.all.delete("folder/":"*.tmp")
  ro.all.copy("folder/":"backup/")

ARCHIVES
  ro.zip("folder/":"archive.zip")
  ro.unzip("archive.zip":"output/")

Run:
  python -m ReiOS main.py
"""


class _ReiOSMeta(type):

    def __str__(cls):
        return _REIOS_HELP

    def __repr__(cls):
        return _REIOS_HELP


class ReiOS(metaclass=_ReiOSMeta):
    """ReiOS file management API."""

    def __call__(self, command: str):
        if not isinstance(command, str):
            raise TypeError("ro(...) expects one command string.")

        name, args = self._parse(command)

        method = getattr(self, name, None)

        if method is None or name.startswith("_") or not callable(method):
            raise ReiOSError(f"Unknown ReiOS command: {name}")

        return method(*args)

    @staticmethod
    def _parse(command: str):
        command = command.strip()

        if not command.endswith(")") or "(" not in command:
            raise ReiOSError(
                'Use command syntax like random("old.txt":"6txt").'
            )

        name, raw = command.split("(", 1)
        name = name.strip()
        raw = raw[:-1].strip()

        if not raw:
            return name, []

        parts = []
        buf = []
        quote = None
        escaped = False

        for char in raw:
            if escaped:
                buf.append(char)
                escaped = False

            elif char == "\\":
                buf.append(char)
                escaped = True

            elif quote:
                buf.append(char)

                if char == quote:
                    quote = None

            elif char in ("'", '"'):
                quote = char
                buf.append(char)

            elif char == ":":
                parts.append("".join(buf).strip())
                buf = []

            else:
                buf.append(char)

        if quote:
            raise ReiOSError("Unclosed quote in command.")

        parts.append("".join(buf).strip())

        values = []

        for part in parts:
            if (
                len(part) >= 2
                and part[0] == part[-1]
                and part[0] in ("'", '"')
            ):
                values.append(part[1:-1])

            elif part.isdigit():
                values.append(int(part))

            else:
                raise ReiOSError(
                    f"Invalid argument: {part!r}. Put text in quotes."
                )

        return name, values

    # ==========================================
    # CREATE
    # ==========================================

    class _Create:

        def __init__(self, owner):
            self.owner = owner

        def file(self, filename):
            path = _path(filename)

            if path.exists():
                raise ReiOSError(f"File already exists: {path}")

            path.parent.mkdir(parents=True, exist_ok=True)
            path.touch()

            return str(path)

        def folder(self, name):
            path = _path(name)
            path.mkdir(parents=True, exist_ok=False)

            return str(path)

    # ==========================================
    # FILE OPERATIONS
    # ==========================================

    def read(self, filename):
        path = _path(filename)

        if not path.is_file():
            raise ReiOSError(f"File not found: {path}")

        return path.read_text(encoding="utf-8")

    def write(self, filename, content):
        path = _path(filename)
        path.parent.mkdir(parents=True, exist_ok=True)

        path.write_text(str(content), encoding="utf-8")

        return str(path)

    def newline(self, content, filename):
        """Append content as a new line."""
        path = _path(filename)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a+", encoding="utf-8") as f:
            f.seek(0)
            existing = f.read()
            if existing and not existing.endswith("\n"):
                f.write("\n")
            f.write(str(content) + "\n")
        return str(path)

    def readline(self, number, filename):
        """Read a 1-based line number."""
        lines = self.read(filename).splitlines()
        if isinstance(number, str) and number.lower() in ("first", "last"):
            if not lines:
                raise ReiOSError("File is empty.")
            return lines[0] if number.lower() == "first" else lines[-1]
        try:
            number = int(number)
        except (TypeError, ValueError):
            raise ReiOSError("Use a line number, 'first', or 'last'.")
        if number < 1:
            raise ReiOSError("Line number must be at least 1.")
        if number > len(lines):
            raise ReiOSError("Line number out of range.")
        return lines[number - 1]

    def readcount(self, text, filename):
        return self.read(filename).count(str(text))

    def readexist(self, text, filename):
        return str(text) in self.read(filename)

    def store(self, content, filename):
        import json
        import re
        content = str(content)
        tags = dict(re.findall(r"<([A-Za-z_]\w*)>(.*?)</\1>", content, re.S))
        values = dict(tags)
        path = _path(filename)
        data = {}
        if path.exists() and path.stat().st_size:
            data = json.loads(self.read(filename))
            if not isinstance(data, dict):
                raise ReiOSError("Stored data must be a JSON object.")
        for key in re.findall(r"\$([A-Za-z_]\w*(?:\.list)?)\$", content):
            if key in tags:
                values[key] = tags[key]
                continue
            prefix = content.split("$" + key + "$", 1)[0]
            if not prefix or tags:
                raise ReiOSError(f"No value for: {key}")
            if key == "list":
                index = max((int(k) for k in data if k.isdigit()), default=0) + 1
                values[str(index)] = prefix
            elif key.endswith(".list"):
                base = key[:-5]
                pattern = re.compile(re.escape(base) + r"(\d+)$")
                indices = [int(m.group(1)) for k in data if (m := pattern.fullmatch(k))]
                values[base + str(max(indices, default=0) + 1)] = prefix
            else:
                values[key] = prefix
        if not values:
            raise ReiOSError("No $name$ placeholders found.")
        data.update(values)
        self.write(filename, json.dumps(data, ensure_ascii=False, indent=4))
        return values

    def restore(self, key, filename):
        import json
        data = json.loads(self.read(filename))
        if not isinstance(data, dict):
            raise ReiOSError("Stored data must be a JSON object.")
        return data.get(str(key).strip("$"))

    def ver(self, filename, variable):
        """Read file content into a variable using the parser."""
        if not isinstance(variable, str) or not variable.isidentifier():
            raise ReiOSError("Variable name must be a valid Python identifier.")

        content = self.read(filename)

        # The parser handles assigning the returned value.
        return content

    def delete(self, filename):
        path = _path(filename)

        if path.is_dir():
            raise ReiOSError(
                "delete() handles files only; use folder.delete() for folders."
            )

        if not path.exists():
            raise ReiOSError(f"File not found: {path}")

        path.unlink()

        return True

    def copy(self, source, destination):
        src = _path(source)
        dst = _path(destination)

        if not src.is_file():
            raise ReiOSError(f"File not found: {src}")

        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)

        return str(dst)

    def move(self, source, destination):
        src = _path(source)
        dst = _path(destination)

        if not src.exists():
            raise ReiOSError(f"Path not found: {src}")

        dst.parent.mkdir(parents=True, exist_ok=True)

        return str(shutil.move(str(src), str(dst)))

    def rename(self, source, destination):
        src = _path(source)
        dst = _path(destination)

        if not src.exists():
            raise ReiOSError(f"Path not found: {src}")

        if dst.exists():
            raise ReiOSError(f"Destination already exists: {dst}")

        dst.parent.mkdir(parents=True, exist_ok=True)
        src.rename(dst)

        return str(dst)

    def random(self, filename, spec):
        src = _path(filename)

        if not src.is_file():
            raise ReiOSError(f"File not found: {src}")

        spec = str(spec)
        digits = ""

        for char in spec:
            if char.isdigit():
                digits += char
            else:
                break

        extension = spec[len(digits):].lstrip(".")

        if not digits or not extension:
            raise ReiOSError(
                'Format must be like "6txt" (length + extension).'
            )

        length = int(digits)
        suffix = "." + extension

        for _ in range(100):
            dst = src.with_name(_safe_name(length) + suffix)

            if not dst.exists():
                src.rename(dst)
                return str(dst)

        raise ReiOSError("Could not generate a unique filename.")

    # ==========================================
    # FILE INFORMATION
    # ==========================================

    def info(self, filename):
        path = _path(filename)

        if not path.exists():
            raise ReiOSError(f"Path not found: {path}")

        stat = path.stat()

        return {
            "name": path.name,
            "path": str(path),
            "is_file": path.is_file(),
            "is_dir": path.is_dir(),
            "size_bytes": stat.st_size if path.is_file() else None,
            "extension": path.suffix,
        }

    def size(self, filename):
        path = _path(filename)

        if not path.is_file():
            raise ReiOSError(f"File not found: {path}")

        return path.stat().st_size

    def extension(self, filename):
        return _path(filename).suffix

    def exists(self, filename):
        return _path(filename).exists()

    # ==========================================
    # SEARCH AND LIST
    # ==========================================

    def search(self, pattern, directory="."):
        root = _path(directory)

        if not root.is_dir():
            raise ReiOSError(f"Directory not found: {root}")

        return [
            str(p)
            for p in root.rglob("*")
            if fnmatch.fnmatch(p.name, str(pattern))
        ]

    def list(self, directory="."):
        root = _path(directory)

        if not root.is_dir():
            raise ReiOSError(f"Directory not found: {root}")

        return sorted(p.name for p in root.iterdir())

    def filter(self, extension, directory="."):
        ext = str(extension)

        if not ext.startswith("."):
            ext = "." + ext

        root = _path(directory)

        if not root.is_dir():
            raise ReiOSError(f"Directory not found: {root}")

        return [
            str(p)
            for p in root.rglob("*")
            if p.is_file() and p.suffix.lower() == ext.lower()
        ]

    # ==========================================
    # FOLDER OPERATIONS
    # ==========================================

    class _Folder:

        def create(self, name):
            path = _path(name)
            path.mkdir(parents=True, exist_ok=False)

            return str(path)

        def delete(self, name):
            path = _path(name)

            if not path.is_dir():
                raise ReiOSError(f"Folder not found: {path}")

            shutil.rmtree(path)

            return True

        def rename(self, source, destination):
            src = _path(source)
            dst = _path(destination)

            if not src.is_dir():
                raise ReiOSError(f"Folder not found: {src}")

            if dst.exists():
                raise ReiOSError(f"Destination already exists: {dst}")

            dst.parent.mkdir(parents=True, exist_ok=True)
            src.rename(dst)

            return str(dst)

        def list(self, directory="."):
            root = _path(directory)

            if not root.is_dir():
                raise ReiOSError(f"Directory not found: {root}")

            return sorted(
                p.name for p in root.iterdir() if p.is_dir()
            )

    # ==========================================
    # BULK OPERATIONS
    # ==========================================

    class _All:

        def __init__(self, owner):
            self.owner = owner

        def size(self, directory="."):
            root = _path(directory)

            if not root.is_dir():
                raise ReiOSError(f"Directory not found: {root}")

            return {
                str(p): p.stat().st_size
                for p in root.rglob("*")
                if p.is_file()
            }

        def random(self, directory, spec):
            root = _path(directory)

            if not root.is_dir():
                raise ReiOSError(f"Directory not found: {root}")

            files = [
                p for p in root.iterdir()
                if p.is_file()
            ]

            return [
                self.owner.random(str(p), spec)
                for p in files
            ]

        def delete(self, directory, pattern):
            root = _path(directory)

            if not root.is_dir():
                raise ReiOSError(f"Directory not found: {root}")

            matches = [
                p for p in root.rglob("*")
                if p.is_file()
                and fnmatch.fnmatch(p.name, str(pattern))
            ]

            for path in matches:
                path.unlink()

            return len(matches)

        def copy(self, directory, destination):
            src = _path(directory)
            dst = _path(destination)

            if not src.is_dir():
                raise ReiOSError(f"Directory not found: {src}")

            dst.mkdir(parents=True, exist_ok=True)
            copied = []

            for path in src.rglob("*"):
                if path.is_file():
                    target = dst / path.relative_to(src)
                    target.parent.mkdir(parents=True, exist_ok=True)

                    shutil.copy2(path, target)
                    copied.append(str(target))

            return copied

    # ==========================================
    # ARCHIVE OPERATIONS
    # ==========================================

    class _Archive:

        def zip(self, source, archive):
            src = _path(source)
            dest = _path(archive)

            if not src.exists():
                raise ReiOSError(f"Path not found: {src}")

            dest.parent.mkdir(parents=True, exist_ok=True)

            with zipfile.ZipFile(
                dest, "w", zipfile.ZIP_DEFLATED
            ) as zf:

                if src.is_file():
                    zf.write(src, src.name)

                else:
                    for path in src.rglob("*"):
                        if path.is_file():
                            zf.write(
                                path,
                                path.relative_to(src.parent)
                            )

            return str(dest)

        def unzip(self, archive, destination):
            src = _path(archive)
            dest = _path(destination)

            if not src.is_file():
                raise ReiOSError(f"Archive not found: {src}")

            dest.mkdir(parents=True, exist_ok=True)

            with zipfile.ZipFile(src) as zf:
                base = dest.resolve()

                for member in zf.infolist():
                    target = (dest / member.filename).resolve()

                    if target != base and base not in target.parents:
                        raise ReiOSError(
                            "Unsafe archive path; extraction cancelled."
                        )

                zf.extractall(dest)

            return str(dest)

    # ==========================================
    # INITIALIZATION
    # ==========================================

    def __init__(self):
        self.create = self._Create(self)
        self.folder = self._Folder()
        self.all = self._All(self)
        self.archive = self._Archive()

        self.zip = self.archive.zip
        self.unzip = self.archive.unzip


ro = ReiOS()
