# ReiOS

A lightweight Python file-management package with a source parser for colon-separated syntax.

## Install

From the project directory:

```bash
python -m pip install .
```

For development, install in editable mode so source changes take effect without reinstalling:

```bash
python -m pip install -e .
```

## Quick start

```python
from ReiOS import ro

ro.write("hello.txt", "Hello World")
print(ro.read("hello.txt"))
```

Normal Python calls work directly. For ReiOS colon syntax, run the script through the parser:

```python
from ReiOS import ro

ro.write("hello.txt":"Hello World")
ro.copy("hello.txt":"backup/hello.txt")
ro.random("old.txt":"6txt")
```

```bash
python -m ReiOS main.py
```

## File operations

```python
ro.read("file.txt")
ro.write("file.txt", "Hello")
ro.newline("Another line", "file.txt")
ro.readline(1, "file.txt")       # 1-based line number
ro.readline("first", "file.txt")
ro.readline("last", "file.txt")
ro.readcount("Hello", "file.txt")
ro.readexist("Hello", "file.txt")
ro.copy("file.txt", "backup/file.txt")
ro.move("file.txt", "other/file.txt")
ro.rename("old.txt", "new.txt")
ro.random("old.txt", "6txt")    # rename to 6 random characters + .txt
ro.delete("file.txt")
```

## Store and restore

Store key-value data as a JSON object in a file. Existing keys are overwritten by normal stores; other keys are preserved.

```python
ro.store("ReiZyuki$name$", "data.txt")
ro.store("<name>ReiZyuki</name><age>28</age>", "data.txt")
print(ro.restore("name", "data.txt"))
```

A missing key returns None. Values are stored as strings.

### Automatic numbering

```python
ro.store("ReizOtaku$list$", "list.txt")
ro.store("ReiZyuki$list$", "list.txt")
```

Fresh file:

```json
{
    "1": "ReizOtaku",
    "2": "ReiZyuki"
}
```

### Named numbering

```python
ro.store("ReizOtaku$name.list$", "names.txt")
ro.store("ReiZyuki$name.list$", "names.txt")
```

Fresh file:

```json
{
    "name1": "ReizOtaku",
    "name2": "ReiZyuki"
}
```

Numbering continues after the highest existing matching number. Other prefixes such as `$title.list$` work independently.

## File information and discovery

```python
ro.info("file.txt")
ro.size("file.txt")
ro.extension("file.txt")
ro.exists("file.txt")
ro.search("*.txt", ".")
ro.list(".")
ro.filter("txt", ".")
```

## Folders, bulk operations and archives

```python
ro.create.file("hello.txt")
ro.create.folder("MyFolder")
ro.folder.create("OtherFolder")
ro.folder.list(".")
ro.folder.rename("OtherFolder", "NewFolder")
ro.folder.delete("NewFolder")

ro.all.size("MyFolder")
ro.all.random("MyFolder", "6txt")
ro.all.delete("MyFolder", "*.tmp")
ro.all.copy("MyFolder", "backup")

ro.zip("MyFolder", "archive.zip")
ro.unzip("archive.zip", "extracted")
```

Deletion is permanent. Check paths before running bulk or folder deletion.

## Read into a variable

With the ReiOS parser:

```python
from ReiOS import ro

ro.ver("data.txt", "data")
print(data)
```

Run with `python -m ReiOS main.py`. The parser rewrites this to a variable assignment. The colon form also works: `ro.ver("data.txt":"data")`.

For ordinary Python, use `data = ro.read("data.txt")`.

## Syntax reference

Inside a script run through the parser, `print(ReiOS)` displays the built-in banner and syntax reference.

Paths in parser-run scripts are resolved relative to the script directory. In normal Python, relative paths use the current working directory.
