import re
import subprocess
import tempfile
from pathlib import Path

def run(cmd, cwd=None):
    res = subprocess.run(cmd, cwd=str(cwd) if cwd else None, text=True,
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if res.returncode != 0:
        raise RuntimeError(f"Command failed: {' '.join(cmd)}\n{res.stderr}")
    return res.stdout

def ensure_repo(repo: str, workdir: str | None) -> Path:
    if re.match(r"^https?://|^git@", repo):
        tmp = Path(workdir).resolve() if workdir else Path(tempfile.mkdtemp(prefix="ptero-addon-"))
        repo_dir = tmp / "repo"
        run(["git", "clone", "--no-tags", "--filter=blob:none", repo, str(repo_dir)])
        return repo_dir
    p = Path(repo).resolve()
    if not (p.exists() and (p / ".git").exists()):
        raise FileNotFoundError(f"Not a git repo: {p}")
    return p

def fetch_branches(repo_dir: Path, base: str, feature: str) -> tuple[str, str]:
    run(["git", "fetch", "origin", base, feature], cwd=repo_dir)
    def ref(name: str) -> str:
        try:
            run(["git", "rev-parse", f"origin/{name}"], cwd=repo_dir)
            return f"origin/{name}"
        except Exception:
            return name
    return ref(base), ref(feature)

def prepare_repo(repo, base, feature, workdir):
    repo_dir = ensure_repo(repo, workdir)
    base_ref, feat_ref = fetch_branches(repo_dir, base, feature)
    return repo_dir, base_ref, feat_ref

def get_remote_url(repo_dir: Path) -> str:
    try:
        url = run(["git", "remote", "get-url", "origin"], cwd=repo_dir).strip()
        if url.startswith("git@github.com:"):
            url = "https://github.com/" + url.split(":", 1)[1].removesuffix(".git")
        return url
    except Exception:
        return ""

def build_blob_url(remote_url: str, feature_branch: str, file_path: str) -> str | None:
    if "github.com" not in remote_url:
        return None
    base = remote_url.rstrip("/")
    if base.endswith(".git"):
        base = base[:-4]
    return f"{base}/blob/{feature_branch}/{file_path}"

def get_name_status(repo_dir: Path, base_ref: str, feat_ref: str) -> dict[str, str]:
    out = run(["git", "diff", "--name-status", base_ref, feat_ref], cwd=repo_dir)
    status = {}
    for line in out.splitlines():
        if not line.strip():
            continue
        s, path = line.split("\t", 1)
        status[path] = s.strip()
    return status

def get_diff(repo_dir: Path, base_ref: str, feat_ref: str) -> str:
    return run(["git", "diff", "--unified=7", base_ref, feat_ref], cwd=repo_dir)

def get_file_at_ref(repo_dir: Path, ref: str, path: str) -> str:
    try:
        return run(["git", "show", f"{ref}:{path}"], cwd=repo_dir)
    except Exception:
        return ""
