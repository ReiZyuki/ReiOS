
"""Source preprocessor for ReiOS custom syntax."""

from __future__ import annotations

import ast
import keyword
import re


_CALL_START = re.compile(r"\bro(?:\.[A-Za-z_]\w*)+\s*\(")


def _matching_paren(source: str, opening: int) -> int:
    depth = 0
    quote = None
    triple = False
    escaped = False
    i = opening

    while i < len(source):
        ch = source[i]

        if quote:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif triple:
                if source.startswith(quote * 3, i):
                    quote = None
                    triple = False
                    i += 2
            elif ch == quote:
                quote = None
        else:
            if ch in ("'", '"'):
                quote = ch
                triple = source.startswith(ch * 3, i)
                if triple:
                    i += 2
            elif ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
                if depth == 0:
                    return i

        i += 1

    raise SyntaxError("Unclosed ReiOS function call")


def _split_arguments(arguments: str):
    """Split arguments at top-level commas or colons."""

    result = []
    current = []
    stack = []
    quote = None
    triple = False
    escaped = False
    i = 0

    while i < len(arguments):
        ch = arguments[i]

        if quote:
            current.append(ch)

            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif triple:
                if arguments.startswith(quote * 3, i):
                    current.extend([quote, quote])
                    i += 2
                    quote = None
                    triple = False
            elif ch == quote:
                quote = None

        else:
            if ch in ("'", '"'):
                quote = ch
                triple = arguments.startswith(ch * 3, i)
                current.append(ch)

                if triple:
                    current.extend([ch, ch])
                    i += 2

            elif ch in "([{":
                stack.append(ch)
                current.append(ch)

            elif ch in ")]}":
                if stack:
                    stack.pop()
                current.append(ch)

            elif ch in (",", ":") and not stack:
                result.append("".join(current).strip())
                current = []

            else:
                current.append(ch)

        i += 1

    result.append("".join(current).strip())
    return result


def _replace_ver_calls(source: str) -> str:
    """Convert ro.ver(file, variable) into variable = ro.read(file)."""

    matches = list(_CALL_START.finditer(source))

    output = []
    cursor = 0

    for match in matches:
        call_name = match.group().split("(")[0].strip()

        if call_name != "ro.ver":
            continue

        opening = source.find("(", match.start(), match.end())
        closing = _matching_paren(source, opening)

        if opening < cursor:
            continue

        arguments = source[opening + 1:closing]
        parts = _split_arguments(arguments)

        if len(parts) != 2:
            raise SyntaxError(
                'ro.ver() requires a filename and a variable name'
            )

        try:
            filename = ast.literal_eval(parts[0])
            variable = ast.literal_eval(parts[1])
        except (ValueError, SyntaxError):
            raise SyntaxError(
                'ro.ver() arguments must be string literals'
            )

        if not isinstance(filename, str):
            raise SyntaxError("ro.ver() filename must be a string")

        if not isinstance(variable, str) or not variable.isidentifier():
            raise SyntaxError("ro.ver() variable must be a valid identifier")

        if keyword.iskeyword(variable):
            raise SyntaxError("Python keywords cannot be variable names")

        output.append(source[cursor:match.start()])
        output.append(f"{variable} = ro.read({filename!r})")

        cursor = closing + 1

    output.append(source[cursor:])
    return "".join(output)


def _replace_top_level_colons(arguments: str) -> str:
    result = []
    stack = []
    quote = None
    triple = False
    escaped = False
    i = 0

    while i < len(arguments):
        ch = arguments[i]

        if quote:
            result.append(ch)

            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif triple:
                if arguments.startswith(quote * 3, i):
                    result.extend([quote, quote])
                    i += 2
                    quote = None
                    triple = False
            elif ch == quote:
                quote = None

        else:
            if ch in ("'", '"'):
                quote = ch
                triple = arguments.startswith(ch * 3, i)
                result.append(ch)

                if triple:
                    result.extend([ch, ch])
                    i += 2

            elif ch in "([{":
                stack.append(ch)
                result.append(ch)

            elif ch in ")]}":
                if stack:
                    stack.pop()
                result.append(ch)

            elif ch == ":" and not stack:
                result.append(",")

            else:
                result.append(ch)

        i += 1

    return "".join(result)


def transform_source(source: str) -> str:
    """Transform ReiOS syntax before Python compilation."""

    # Handle ro.ver() before ordinary argument conversion.
    source = _replace_ver_calls(source)

    # Support print(ReiOS) banner.
    source = re.sub(
        r"(?m)^(?P<indent>[ \t]*)print\s*\(\s*ReiOS\s*\)(?P<tail>[ \t]*(?:\#.*)?)$",
        lambda m: (
            m.group("indent")
            + 'print(__import__("ReiOS").ReiOS)'
            + m.group("tail")
        ),
        source,
    )

    matches = list(_CALL_START.finditer(source))

    if not matches:
        return source

    output = []
    cursor = 0

    for match in matches:
        opening = source.find("(", match.start(), match.end())
        closing = _matching_paren(source, opening)

        if opening < cursor:
            continue

        output.append(source[cursor:opening + 1])
        output.append(
            _replace_top_level_colons(
                source[opening + 1:closing]
            )
        )
        output.append(")")

        cursor = closing + 1

    output.append(source[cursor:])
    return "".join(output)


def run_file(filename: str, argv=None):
    """Transform and execute a ReiOS Python script."""

    import sys
    import os
    from pathlib import Path

    path = Path(filename).expanduser().resolve()

    if not path.is_file():
        raise FileNotFoundError(path)

    source = path.read_text(encoding="utf-8")
    transformed = transform_source(source)

    old_argv = sys.argv[:]
    old_path = sys.path[:]
    old_cwd = os.getcwd()

    try:
        sys.argv = [str(path)] + list(argv or [])
        sys.path.insert(0, str(path.parent))
        os.chdir(path.parent)

        namespace = {
            "__name__": "__main__",
            "__file__": str(path),
            "__package__": None,
            "__cached__": None,
            "__builtins__": __builtins__,
        }

        code = compile(transformed, str(path), "exec")
        exec(code, namespace, namespace)

    finally:
        sys.argv = old_argv
        sys.path[:] = old_path
        os.chdir(old_cwd)
