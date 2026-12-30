import tempfile
from pathlib import Path
from ReiOS import ro

with tempfile.TemporaryDirectory() as td:
    old = Path(td) / "old.txt"
    old.write_text("hello", encoding="utf-8")
    renamed = Path(ro.random(str(old), "6txt"))
    assert renamed.exists() and renamed.suffix == ".txt" and len(renamed.stem) == 6
    assert ro.read(str(renamed)) == "hello"
    ro.write(str(Path(td) / "new.txt"), "world")
    assert ro.read(str(Path(td) / "new.txt")) == "world"
    assert ro("exists(" + '"' + str(renamed) + '"' + ")") is True
print("ReiOS smoke test: PASS")
