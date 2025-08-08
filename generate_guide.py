#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import argparse
from pathlib import Path
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.panel import Panel

from modules.config import DEFAULT_REPO, DEFAULT_BASE, DEFAULT_FEATURE
from modules.git_utils import prepare_repo, get_name_status, get_diff, get_remote_url
from modules.file_ops import ensure_out_dir, export_added_files, write_text
from modules.diff_parser import parse_grouped_by_file, force_api_before
from modules.html_render import render_html, render_index  # render_index now optional

console = Console()

def main():
    parser = argparse.ArgumentParser(description="Generate Pterodactyl addon installation guide (HTML) from git diff.")
    parser.add_argument("--repo", default=DEFAULT_REPO)
    parser.add_argument("--base", default=DEFAULT_BASE)
    parser.add_argument("--feature", default=DEFAULT_FEATURE)
    parser.add_argument("--outroot", default=".")
    parser.add_argument("--workdir", default=None)
    parser.add_argument("--index", action="store_true", help="Also generate a tiny index.html that links to paneledit.html")
    args = parser.parse_args()

    console.rule("[bold]Pterodactyl Addon Installer Guide Generator[/bold]")
    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"),
                  transient=True, console=console) as progress:
        progress.add_task(description="Preparing repository…", total=None)
        repo_dir, base_ref, feat_ref = prepare_repo(args.repo, args.base, args.feature, args.workdir)

    remote_url = get_remote_url(repo_dir)
    console.log(f"[cyan]Repo:[/cyan] {repo_dir}")
    console.log(f"[cyan]Base:[/cyan] {base_ref}  [magenta]Feature:[/magenta] {feat_ref}")

    out_dir = Path(args.outroot).resolve() / args.feature
    ensure_out_dir(out_dir)
    console.log(f"[green]Output dir:[/green] {out_dir}")

    status = get_name_status(repo_dir, base_ref, feat_ref)
    added_files = [p for p, s in status.items() if s.upper().startswith("A")]
    if added_files:
        console.log(f"[yellow]Added files → exporting to panel_files/ ({len(added_files)} files)[/yellow]")
        export_added_files(repo_dir, feat_ref, added_files, out_dir / "panel_files")
    else:
        console.log("[yellow]No new files to export.[/yellow]")

    diff_text = get_diff(repo_dir, base_ref, feat_ref)
    if not diff_text.strip():
        console.print(Panel.fit("No differences between branches.", border_style="yellow"))

    console.log("Parsing diff per file …")
    grouped = parse_grouped_by_file(diff_text, repo_dir, base_ref, feat_ref, added_files)
    force_api_before(grouped)

    console.log("Rendering HTML …")
    html = render_html(grouped, repo_dir, base_ref, feat_ref, remote_url, args.base, args.feature)
    write_text(out_dir / "paneledit.html", html)
    console.log(f"[green]Wrote[/green] {out_dir / 'paneledit.html'}")

    if args.index:
        index_html = render_index(args.feature)
        write_text(out_dir / "index.html", index_html)
        console.log(f"[green]Wrote[/green] {out_dir / 'index.html'}")

    console.rule("[bold green]Done[/bold green]")
    console.print(f"[bold]Panel files:[/bold] {out_dir / 'panel_files'}")

if __name__ == "__main__":
    main()
