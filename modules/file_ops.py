from pathlib import Path
from .git_utils import get_file_at_ref

def ensure_out_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)

def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")

def export_added_files(repo_dir: Path, feat_ref: str, added_paths: list[str], panel_dir: Path) -> None:
    panel_dir.mkdir(parents=True, exist_ok=True)
    for rel in added_paths:
        content = get_file_at_ref(repo_dir, feat_ref, rel)
        target = panel_dir / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8", errors="ignore")
