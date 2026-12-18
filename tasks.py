"""Project tasks: `uv run invoke --list`."""

import re
from datetime import datetime
from pathlib import Path

from invoke import Context
from invoke.tasks import task

REPO = "https://github.com/daturkel/ms"
LEVELS = ("major", "minor", "patch")


def release_changelog(version: str, changelog: Path = Path("CHANGELOG.md")) -> None:
    """Move CHANGELOG.md's Unreleased entries under a heading for `version`, and update the
    compare links at the bottom (adding them on the first release)."""
    text = changelog.read_text()
    text = text.replace(
        "## [Unreleased]\n",
        f"## [Unreleased]\n\n## [{version}] - {datetime.now().astimezone().date()}\n",
        1,
    )
    pattern = r"^\[Unreleased\]: (.*)/compare/(.*)\.\.\.HEAD$"
    if re.search(pattern, text, flags=re.MULTILINE):
        text = re.sub(
            pattern,
            rf"[Unreleased]: \1/compare/{version}...HEAD\n[{version}]: \1/compare/\2...{version}",
            text,
            count=1,
            flags=re.MULTILINE,
        )
    else:  # first release: there is nothing to compare against yet
        text = text.rstrip("\n") + (
            f"\n\n[Unreleased]: {REPO}/compare/{version}...HEAD\n"
            f"[{version}]: {REPO}/releases/tag/{version}\n"
        )
    changelog.write_text(text)


def version_args(level: str) -> str:
    """`uv version` arguments for a bump level (major, minor, patch) or an exact version."""
    return f"--bump {level}" if level in LEVELS else level


def new_version(output: str) -> str:
    """Parse the new version out of `uv version` output ("name 0.1.0 => 0.2.0")."""
    return output.strip().split("=>")[-1].strip().split()[-1]


@task
def bump(c: Context, level: str, dry_run: bool = False) -> None:
    """Bump the version, update the changelog, commit, tag and push.

    Args:
        level: major, minor, patch, or an exact version such as 0.1.0
        dry_run: show what would happen without doing it
    """
    branch = c.run("git branch --show-current", hide=True).stdout.strip()
    if branch != "main":
        print(f"Error: must be on main (currently on '{branch}')")
        raise SystemExit(1)
    if c.run("git status --porcelain", hide=True).stdout.strip():
        print("Error: uncommitted changes; commit or stash them first")
        raise SystemExit(1)

    if dry_run:
        version = new_version(
            c.run(f"uv version {version_args(level)} --dry-run", hide=True).stdout
        )
        print(
            f"[DRY RUN] Would bump to {version} and move the Unreleased changelog entries under it"
        )
        print(
            "[DRY RUN] Would commit pyproject.toml, uv.lock and CHANGELOG.md "
            f'as "bump to {version}"'
        )
        print(f"[DRY RUN] Would push the commit, then create and push tag {version}")
        return

    c.run("git pull", pty=True)
    version = new_version(c.run(f"uv version {version_args(level)}", hide=True).stdout)
    print(f"Bumped version to {version}")
    release_changelog(version)
    c.run("git add pyproject.toml uv.lock CHANGELOG.md", pty=True)
    c.run(f'git commit -m "bump to {version}"', pty=True)
    c.run("git push", pty=True)
    c.run(f"git tag {version}", pty=True)
    c.run(f"git push origin {version}", pty=True)
    print(f"Tagged {version}. Now publish a GitHub Release on that tag to upload it to PyPI.")
