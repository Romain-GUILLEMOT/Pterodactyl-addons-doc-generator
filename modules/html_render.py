# modules/html_render.py
import html as _html
from string import Template
from typing import Dict, List
from .diff_parser import HunkInstruction
from .git_utils import get_file_at_ref, build_blob_url

def branch_to_module_name(branch: str) -> str:
    name = branch.replace("-", " ").strip()
    return " ".join(w.capitalize() for w in name.split())

def _rstrip_lines(lines: List[str]) -> List[str]:
    return [l.rstrip() for l in lines]

def _strip_trailing_blank_lines(lines: List[str]) -> List[str]:
    i = len(lines) - 1
    while i >= 0 and lines[i].strip() == "":
        i -= 1
    return lines[: i + 1]

def is_final_closing_brace_char(text: str) -> bool:
    stripped = text.rstrip()
    return bool(stripped) and stripped[-1] == "}"

def before_ctx_is_at_final_brace(file_text: str, before_ctx: List[str]) -> bool:
    """
    True only if:
      - file's last non-whitespace character is '}'
      - and 'before_ctx' exactly matches the tail of the file (ignoring right-side whitespace),
        starting at that final '}' line.
    Otherwise False.
    """
    if not before_ctx:
        return False
    lines = file_text.splitlines()
    lines = _strip_trailing_blank_lines(lines)
    if not lines:
        return False
    if not is_final_closing_brace_char("\n".join(lines)):
        return False
    k = min(len(lines), len(before_ctx))
    file_tail = _rstrip_lines(lines[-k:])
    ctx_tail  = _rstrip_lines(before_ctx[:k])
    return file_tail == ctx_tail

def code_block(text: str) -> str:
    return (
        '<pre class="code"><button class="copy-btn" title="Copy">Copy</button>'
        f'<code>{_html.escape(text)}</code></pre>'
    )

def code_lines(lines: List[str]) -> str:
    joined = "\n".join(lines)
    if joined.strip() == "":
        return ""  # skip whitespace-only hunks
    return code_block(joined)

# ---------- CSS + HTML shell (Template) ----------

CSS = r"""
:root{
  --bg:#0b0d10; --panel:#12161b; --muted:#98a2b3; --text:#e6e7e9;
  --accent:#6ee7ff; --accent-2:#8b5cf6; --border:#1f2937;
  --code-bg:#0f1317; --chip-bg:#1a2028; --shadow:0 10px 30px rgba(0,0,0,.35);
}
:root.light{
  --bg:#f7f8fa; --panel:#ffffff; --muted:#475569; --text:#0f172a;
  --accent:#2563eb; --accent-2:#7c3aed; --border:#e5e7eb;
  --code-bg:#f3f4f6; --chip-bg:#f1f5f9; --shadow:0 10px 30px rgba(0,0,0,.08);
}
*{box-sizing:border-box}
html,body{margin:0;padding:0;background:var(--bg);color:var(--text);font:15px/1.55 system-ui,-apple-system,Segoe UI,Roboto,Ubuntu,Cantarell,Noto Sans,sans-serif}
.container{max-width:1100px;margin:24px auto;padding:0 16px}
.header{display:flex;align-items:center;justify-content:space-between;gap:12px;background:linear-gradient(135deg,var(--panel),var(--panel));border:1px solid var(--border);border-radius:16px;padding:14px 16px;box-shadow:var(--shadow)}
h1{font-size:20px;margin:0}
.meta{display:flex;gap:8px;flex-wrap:wrap;color:var(--muted);font-size:12px}
.meta .chip{background:var(--chip-bg);border:1px solid var(--border);padding:4px 8px;border-radius:999px}
.theme-toggle{border:1px solid var(--border);background:var(--chip-bg);border-radius:10px;padding:6px 10px;cursor:pointer;font-size:12px}
.panel{margin-top:16px;background:var(--panel);border:1px solid var(--border);border-radius:16px;box-shadow:var(--shadow)}
.panel .body{padding:16px}
h2{font-size:18px;margin:0 0 10px}
.lead{color:var(--muted);margin:0 0 12px}
hr{border:0;border-top:1px solid var(--border);margin:14px 0}
.section{margin-top:8px}
.file{border-top:1px solid var(--border)}
.file:first-child{border-top:0}
.file .head{padding:10px 14px}
.file .path{font-weight:700;overflow:auto}
.step{border-top:1px dashed var(--border)}
.step:first-child{border-top:0}
.step .head{display:flex;gap:8px;padding:10px 14px;align-items:center}
.step .idx{min-width:60px;height:26px;border-radius:8px;background:var(--chip-bg);border:1px solid var(--border);display:inline-grid;place-items:center;font-weight:600;color:var(--accent)}
.step .title{font-weight:600}
.reco{margin:0 14px 10px}
.block{padding:0 14px 14px}
.kv{margin:8px 0;color:var(--muted)}
.kv .k{color:var(--text);font-weight:600;margin-right:6px}
pre.code{position:relative;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:12px;overflow:auto;white-space:pre-wrap;word-wrap:break-word}
pre.code code{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,"Liberation Mono",monospace;font-size:13px}
.copy-btn{position:absolute;top:8px;right:8px;border:1px solid var(--border);background:var(--chip-bg);color:var(--text);padding:4px 8px;border-radius:8px;cursor:pointer;font-size:12px}
.copy-btn:active{transform:scale(0.98)}
.disclaimer{color:var(--muted);font-size:12px;margin-top:16px;text-align:center}
a{color:var(--accent)}
blockquote{margin:10px 0;border-left:3px solid var(--accent-2);padding:8px 12px;background:color-mix(in oklab, var(--accent-2) 10%, transparent);border-radius:8px;color:var(--text)}
@media (max-width: 720px){
  .container{padding:0 12px}
  .step .idx{min-width:48px}
}
"""

HTML_SHELL_TPL = Template(r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>$TITLE</title>
<style>$CSS</style>
</head>
<body>
  <div class="container">
    <div class="header">
      <h1>$TITLE</h1>
      <div class="meta">
        <span class="chip">Module: <b>$MODULE_NAME</b></span>
        <span class="chip">Base: <b>$BASE_BRANCH</b></span>
        <span class="chip">Addon: <b>$FEATURE_BRANCH</b></span>
        <span class="chip">Repository: <b>$REPO_NAME</b></span>
      </div>
      <button class="theme-toggle" id="themeBtn" title="Toggle theme">Toggle theme</button>
    </div>

    <div class="panel">
      <div class="body">
        <h2>1. Upload panel_files</h2>
        <p class="lead">
          Upload the content of <code>panel_files/</code> into your panel root, preserving directories.
          Do not overwrite files that you customized unless you know what you are doing.
        </p>

        <hr/>
        <h2>2. Apply code edits</h2>
        <p class="lead">Follow the sub-steps for each file. For <b>ADD</b> we show either <b>Before</b> or <b>After</b> to guide placement precisely.</p>
        $FILE_STEPS

        <hr/>
        <h2>3. Node & Yarn (install once)</h2>
$NODE_BLOCK

        <hr/>
        <h2>4. Build front-end assets</h2>
$BUILD_BLOCK

        <hr/>
        <h2>5. Database & optimize</h2>
$DB_BLOCK

        <p class="disclaimer">This guide was generated by a Python script from a git diff. Review carefully; there may be mistakes or edge cases.</p>
      </div>
    </div>
  </div>
<script>
(function(){
  const root = document.documentElement;
  const key = 'ptero_guide_theme';
  const btn = document.getElementById('themeBtn');
  function apply(mode){
    if(mode === 'light'){ root.classList.add('light'); root.classList.remove('dark'); }
    else { root.classList.add('dark'); root.classList.remove('light'); }
    localStorage.setItem(key, mode);
  }
  const stored = localStorage.getItem(key);
  if(stored){ apply(stored); } else { apply('dark'); }
  btn.addEventListener('click', function(){
    const current = root.classList.contains('light') ? 'light' : 'dark';
    apply(current === 'light' ? 'dark' : 'light');
  });

  // Copy buttons
  document.querySelectorAll('pre.code').forEach(function(pre){
    const btn = pre.querySelector('.copy-btn');
    if(!btn) return;
    btn.addEventListener('click', function(){
      const code = pre.querySelector('code').innerText;
      navigator.clipboard.writeText(code).then(()=>{ btn.textContent='Copied'; setTimeout(()=>btn.textContent='Copy',1200); });
    });
  });
})();
</script>
</body>
</html>
""")

# ---------- Rendering ----------

def render_file_sections(grouped: Dict[str, List[HunkInstruction]],
                         repo_dir, base_ref: str, feat_ref: str,
                         remote_url: str, feature_branch: str) -> str:
    parts = []
    file_index = 0
    for file_path in sorted(grouped.keys()):
        file_index += 1
        hunks = grouped[file_path]

        # Heavy change hint with GitHub link
        total = sum(len(h.added_block) + len(h.removed_block) for h in hunks)
        reco = ""
        if total > 200 or len(hunks) >= 6:
            url = build_blob_url(remote_url, feature_branch, file_path)
            reco = (
                '<blockquote class="reco"><b>Recommendation:</b> this file is heavily modified. '
                'You may replace the entire file with the addon version: '
                f'<a href="{_html.escape(url) if url else "#"}" target="_blank" rel="noopener">view on GitHub</a>.</blockquote>'
            )

        # Load file texts once (used for final-brace heuristic on non-special files)
        addon_text = get_file_at_ref(repo_dir, feat_ref, file_path)
        base_text  = get_file_at_ref(repo_dir, base_ref, file_path)

        sub = []
        step_idx = 0
        for h in hunks:
            # Skip whitespace-only steps
            if ("".join(h.added_block).strip()=="" and "".join(h.removed_block).strip()==""):
                continue

            step_idx += 1
            header = f"2.{file_index}.{step_idx}"
            title = f'In <code>{_html.escape(file_path)}</code>'

            if h.kind == "add":
                # Special rule: routes/api-client.php → ALWAYS After, 7 lines, no final-brace messaging
                if file_path.endswith("routes/api-client.php"):
                    label = "After"
                    ctx_lines = (h.after_ctx[-7:] if h.after_ctx else ["(Beginning of file or no nearby context)"])
                    ctx_html = code_lines(ctx_lines)
                    body = (
                        f'<div class="kv"><span class="k">{label}:</span></div>'
                        f'{ctx_html}'
                        f'<div class="kv"><span class="k">ADD</span></div>'
                        f'{code_lines(h.added_block)}'
                    )

                else:
                    # Default behavior: prefer Before if present, else After
                    label = "Before" if h.before_ctx else "After"
                    ctx_lines = h.before_ctx if h.before_ctx else (h.after_ctx if h.after_ctx else ["(Beginning of file or no nearby context)"])
                    ctx_html = code_lines(ctx_lines)

                    placement = ""
                    # Only show "final brace" placement when context truly matches the file's tail ending with '}'
                    if label == "Before":
                        file_text = addon_text or base_text or ""
                        if before_ctx_is_at_final_brace(file_text, h.before_ctx):
                            placement = '<div class="kv"><span class="k">Placement:</span> Insert <b>above the final closing brace `}` of the file</b>.</div>'

                    body = (
                        (placement or f'<div class="kv"><span class="k">{label}:</span></div>')
                        + ctx_html
                        + '<div class="kv"><span class="k">ADD</span></div>'
                        + code_lines(h.added_block)
                    )

            elif h.kind == "remove":
                body = (
                    '<div class="kv"><span class="k">After:</span></div>'
                    + code_lines(h.after_ctx if h.after_ctx else ["(Beginning of file or no nearby context)"])
                    + '<div class="kv"><span class="k">REMOVE</span></div>'
                    + code_lines(h.removed_block)
                )

            else:  # replace
                old_html = code_lines(h.removed_block)
                new_html = code_lines(h.added_block)
                if not old_html and not new_html:
                    # Both sides whitespace-only: skip
                    step_idx -= 1
                    continue
                if not old_html:
                    old_html = code_block("(empty)")
                if not new_html:
                    new_html = code_block("(empty)")
                body = (
                    '<div class="kv"><span class="k">REPLACE — Old</span></div>'
                    + old_html
                    + '<div class="kv"><span class="k">REPLACE — New</span></div>'
                    + new_html
                )

            sub.append(f"""
            <div class="step">
              <div class="head">
                <div class="idx">{header}</div>
                <div class="title">{title}</div>
              </div>
              <div class="block">{body}</div>
            </div>
            """)

        if not sub:
            continue

        parts.append(f"""
        <div class="file section">
          <div class="head">
            <div class="path">File: <code>{_html.escape(file_path)}</code></div>
          </div>
          {reco}
          {''.join(sub)}
        </div>
        """)

    return "\n".join(parts)

def render_html(grouped: Dict[str, List[HunkInstruction]],
                repo_dir, base_ref: str, feat_ref: str,
                remote_url: str, base_branch: str, feature_branch: str) -> str:
    files_html = render_file_sections(grouped, repo_dir, base_ref, feat_ref, remote_url, feature_branch)

    node_block = code_block("""# Install Node.js 16 (Debian/Ubuntu). Skip if Node 16 already installed.
curl -fsSL https://deb.nodesource.com/setup_16.x | sudo -E bash -
apt -y install nodejs

# Install Yarn (if missing)
npm i -g yarn""")

    build_block = code_block("""cd /var/www/pterodactyl
yarn install
yarn build:production""")

    db_block = code_block("""php artisan migrate --force --seed
php artisan optimize""")

    title = f"{branch_to_module_name(feature_branch)} — Installation Guide"
    tpl_data = {
        "TITLE": _html.escape(title),
        "CSS": CSS,
        "MODULE_NAME": _html.escape(branch_to_module_name(feature_branch)),
        "BASE_BRANCH": _html.escape(base_branch),
        "FEATURE_BRANCH": _html.escape(feature_branch),
        "REPO_NAME": "Pterodactyl-Free-Addons",
        "FILE_STEPS": files_html,
        "NODE_BLOCK": node_block,
        "BUILD_BLOCK": build_block,
        "DB_BLOCK": db_block,
    }
    return HTML_SHELL_TPL.substitute(tpl_data)

def render_index(branches: List[str]) -> str:
    """Optional: small index page linking to each branch's paneledit.html."""
    items = "\n".join(f"<li><a href='{_html.escape(b)}/paneledit.html'>{_html.escape(b)}</a></li>" for b in branches)
    return f"""<!doctype html>
<meta charset="utf-8">
<title>Addons index</title>
<style>
body {{ font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif; background:#0b0d10; color:#e6e7e9; padding:24px; }}
a {{ color:#6ee7ff; text-decoration:none; }} a:hover {{ text-decoration:underline; }}
ul {{ line-height:1.8; }}
</style>
<h1>Addons</h1>
<ul>
{items}
</ul>
"""
