import re
from dataclasses import dataclass, field
from typing import List, Dict
from .config import IGNORE_PATTERNS, API_ALWAYS_BEFORE, NO_NEWLINE_MARK
from .git_utils import get_file_at_ref

FILE_HEADER_RE = re.compile(r"^diff --git a/(.+?) b/(.+?)\s*$")

def any_match(path: str, patterns: List[str]) -> bool:
    return any(re.search(p, path, flags=re.IGNORECASE) for p in patterns)

@dataclass
class HunkInstruction:
    file_path: str
    kind: str                   # 'add' | 'replace' | 'remove'
    before_ctx: List[str]       # next lines (for "Before")
    after_ctx: List[str]        # previous lines (for "After")
    added_block: List[str] = field(default_factory=list)
    removed_block: List[str] = field(default_factory=list)

@dataclass
class DiffState:
    current_file: str | None = None
    ctx_before_buf: List[str] = field(default_factory=list)
    in_change: bool = False
    after_ctx_buf: List[str] = field(default_factory=list)
    added: List[str] = field(default_factory=list)
    removed: List[str] = field(default_factory=list)

def parse_grouped_by_file(diff_text: str,
                          repo_dir,
                          base_ref: str,
                          feat_ref: str,
                          added_files: List[str],
                          default_ctx: int = 5) -> Dict[str, List[HunkInstruction]]:
    by_file: Dict[str, List[HunkInstruction]] = {}
    state = DiffState()

    def flush_hunk():
        if state.current_file and (state.added or state.removed):
            added = [l for l in state.added if l.strip() != NO_NEWLINE_MARK]
            removed = [l for l in state.removed if l.strip() != NO_NEWLINE_MARK]

            if (not added and not removed) or (
                "".join(added).strip() == "" and "".join(removed).strip() == ""
            ):
                # whitespace-only → drop
                _reset()
                return

            # build contexts
            after_ctx, before_ctx = [], []
            # After = previous lines
            for line in reversed(state.ctx_before_buf):
                s = line.strip()
                if s and s != NO_NEWLINE_MARK:
                    after_ctx.append(line)
                    if len(after_ctx) >= default_ctx:
                        break
            after_ctx = list(reversed(after_ctx))
            # Before = next lines
            for line in state.after_ctx_buf:
                s = line.strip()
                if s and s != NO_NEWLINE_MARK:
                    before_ctx.append(line)
                    if len(before_ctx) >= default_ctx:
                        break

            kind = "replace" if (added and removed) else ("add" if added else "remove")
            by_file.setdefault(state.current_file, []).append(
                HunkInstruction(
                    file_path=state.current_file,
                    kind=kind,
                    before_ctx=before_ctx,
                    after_ctx=after_ctx,
                    added_block=added,
                    removed_block=removed,
                )
            )
        _reset()

    def _reset():
        state.added.clear()
        state.removed.clear()
        state.ctx_before_buf.clear()
        state.after_ctx_buf.clear()
        state.in_change = False

    # Filter out ignored files and brand-new files from the raw diff
    filtered_lines: List[str] = []
    current_file: str | None = None
    skip_current = False
    for raw in diff_text.splitlines():
        if raw.startswith("diff --git "):
            m = FILE_HEADER_RE.match(raw)
            current_file = m.group(2) if m else None
            skip_current = False
            if current_file and (current_file in added_files or any_match(current_file, IGNORE_PATTERNS)):
                skip_current = True
            if not skip_current:
                filtered_lines.append(raw)
        else:
            if not skip_current:
                filtered_lines.append(raw)

    # Parse the filtered diff
    for raw in "\n".join(filtered_lines).splitlines():
        if raw.startswith("diff --git "):
            flush_hunk()
            m = FILE_HEADER_RE.match(raw)
            state.current_file = m.group(2) if m else None
        elif raw.startswith("@@"):
            flush_hunk()
        else:
            if state.current_file is None:
                continue
            if raw.startswith("+") and not raw.startswith("+++"):
                state.added.append(raw[1:]); state.in_change = True
            elif raw.startswith("-") and not raw.startswith("---"):
                state.removed.append(raw[1:]); state.in_change = True
            else:
                line = raw[1:] if raw.startswith(" ") else raw
                if state.in_change:
                    state.after_ctx_buf.append(line)  # future "Before"
                else:
                    state.ctx_before_buf.append(line) # past "After"

    flush_hunk()

    # Tweak contexts for API routes: always "Before" with 7 lines
    # (actual slicing is done in force_api_before)
    return by_file

def force_api_before(by_file: Dict[str, List[HunkInstruction]]) -> None:
    for fpath, hunks in by_file.items():
        if fpath in API_ALWAYS_BEFORE:
            for h in hunks:
                # 7 lines of "Before"
                h.before_ctx = h.before_ctx[:7] if h.before_ctx else []
