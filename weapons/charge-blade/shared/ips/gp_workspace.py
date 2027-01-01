"""Fresh scratch location for the isolated historical packagers."""
from pathlib import Path

# The bilingual guide shipped a literal username placeholder. No local path is read.
GUIDE_EXAMPLE = "\\".join(("C:", "Users", "<用户名>", "AppData", "Roaming", "Azahar"))
_root = None


def use_new_directory(path: Path) -> None:
    global _root
    path.mkdir()
    _root = path


def project_root() -> Path:
    if _root is None:
        raise RuntimeError("Use tools/gp.py to build in an isolated directory")
    return _root
