#!/usr/bin/env python3
"""Record the state of a Git working tree, list what changed since a record, or judge that change.

Usage: tree-state.py record <root> <dir> [--large]
       tree-state.py changes <root> <dir> <commit> <staged> <working> [--large]
       tree-state.py direct <root> <dir> <commit> <staged> <working> [--large]
  <root>  the working tree
  <dir>   the run's exchange directory. The objects and index files of a record
          go there, so the repository's object store and index stay as they are.

record prints three lines: the commit, or "unborn" in a repository with no
commit yet; the tree of what is staged; and the tree of the working tree,
untracked files and file modes included. It does not cover files matched by
.gitignore, edits inside submodules, or line-ending-only changes Git
normalizes.

changes takes the three lines of an earlier record made with the same <dir>,
records the state again, and prints "unchanged" or one line per change:
  commit <old> -> <new>
  staged <status> <path>
  working <status> <path>
<status> is Git's letter: A added, D deleted, M content or mode changed, T type
changed.

direct takes the same arguments and judges the change against the limit of
multi-agent-cowork's direct edit, the change its main agent may make itself:
at most 2 files, 10 added lines and 10 deleted lines, in files that existed
and still exist, with nothing staged and no new commit. It prints the lines of
changes, then its verdict, and for a change within the limit the patch.

A record copies the files Git has no object for yet, untracked or modified,
into <dir>/objects. When they hold more than 1 GB it copies nothing and exits
with 3, unless --large is given.

Exit codes:
  0   done
  1   failed, with the reason on stderr: what it printed is not a record
  3   more than 1 GB to copy: do what the message on stderr says
  4   direct: the change is over the limit
  64  wrong arguments
"""
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile

# A record that would copy more than this needs --large.
LIMIT_BYTES = 10 ** 9
# The limit of multi-agent-cowork's direct edit: the most files it may change, and the most lines
# it may add and the most it may delete. That skill's references/direct-edit.md cites the limit
# in the words of DIRECT_LIMIT.
DIRECT_FILES = 2
DIRECT_LINES = 10
DIRECT_LIMIT = f"{DIRECT_FILES} files, {DIRECT_LINES} added lines, {DIRECT_LINES} deleted lines"
USAGE = """usage: tree-state.py record <root> <dir> [--large]
       tree-state.py changes <root> <dir> <commit> <staged> <working> [--large]
       tree-state.py direct <root> <dir> <commit> <staged> <working> [--large]"""


class Failed(Exception):
    """A record could not be made; the message says why."""


class TooLarge(Exception):
    """A record would copy more than the limit; the message says what to do."""


def git(root, *args, env=None):
    try:
        return subprocess.run(["git", "-C", root, *args], capture_output=True, env=env)
    except OSError as error:
        raise Failed(f"cannot run git: {error}")


def output(root, *args, env=None):
    """Return what a git command prints, as text that keeps any byte of a path."""
    result = git(root, *args, env=env)
    if result.returncode != 0:
        reason = os.fsdecode(result.stderr).strip()
        raise Failed(reason or f"git {args[0]} exited with {result.returncode}")
    return os.fsdecode(result.stdout)


def git_path(top, name):
    """Return the absolute path of a file in the repository's Git directory."""
    return os.path.join(top, output(top, "rev-parse", "--git-path", name).rstrip("\n"))


def alternate(path):
    """Return path as an entry of GIT_ALTERNATE_OBJECT_DIRECTORIES; quoted, a ':' in it does not end the entry."""
    return '"' + path.replace("\\", "\\\\").replace('"', '\\"') + '"'


def megabytes(size):
    return round(size / 10 ** 6)


def files_to_copy(top):
    """Return (size, path) of each file Git has no object for yet, largest first."""
    names = output(top, "ls-files", "-z", "--others", "--modified", "--exclude-standard").split("\0")
    found = []
    for name in set(names) - {""}:
        try:
            info = os.lstat(os.path.join(top, name))
        except OSError:
            # A deleted file is listed as modified.
            continue
        if stat.S_ISREG(info.st_mode):
            found.append((info.st_size, name))
    return sorted(found, reverse=True)


def too_large(files, total, objects):
    noun = "file" if len(files) == 1 else "files"
    lines = [f"tree-state: a record would copy {megabytes(total)} MB into {objects}.",
             f"Git has no object yet for {len(files)} untracked or modified {noun}. The largest:"]
    lines += [f"  {megabytes(size):>8} MB  {name}" for size, name in files[:5]]
    lines += ["Nothing was copied. Ask the user whether to go on, or to ignore the files first",
              "(.gitignore or .git/info/exclude). To go on, run this again with --large, and pass",
              "--large for the rest of the run."]
    return TooLarge("\n".join(lines))


def record(root, exchange, large):
    """Return the top of the working tree, the environment that reaches its objects, and the three hashes."""
    if not os.path.isdir(exchange):
        raise Failed(f"no such directory: {exchange}")
    top = output(root, "rev-parse", "--show-toplevel").rstrip("\n")
    objects = os.path.join(os.path.abspath(exchange), "objects")
    files = files_to_copy(top)
    total = sum(size for size, _ in files)
    if total > LIMIT_BYTES and not large:
        raise too_large(files, total, objects)
    os.makedirs(objects, exist_ok=True)
    # New objects go to the exchange directory; the repository's own are read through the alternate.
    env = dict(os.environ, GIT_OBJECT_DIRECTORY=objects,
               GIT_ALTERNATE_OBJECT_DIRECTORIES=alternate(git_path(top, "objects")))
    head = git(top, "rev-parse", "--verify", "-q", "HEAD")
    commit = os.fsdecode(head.stdout).strip() if head.returncode == 0 else "unborn"
    with tempfile.TemporaryDirectory(dir=exchange, prefix="tree-state.") as scratch:
        # write-tree notes the trees it wrote in the index it reads. In the real index those notes
        # would name objects that leave with the exchange directory, so it reads a copy.
        staged_index = os.path.join(scratch, "staged")
        index = git_path(top, "index")
        if os.path.exists(index):
            shutil.copyfile(index, staged_index)
        staged = output(top, "write-tree", env=dict(env, GIT_INDEX_FILE=staged_index)).strip()
        # An index that starts empty takes the whole working tree, apart from ignored files.
        working_index = os.path.join(scratch, "working")
        output(top, "add", "-A", env=dict(env, GIT_INDEX_FILE=working_index))
        working = output(top, "write-tree", env=dict(env, GIT_INDEX_FILE=working_index)).strip()
    return top, env, [commit, staged, working]


def diff(top, env, old, new, form):
    """Return what git diff-tree prints for two trees in one form, such as --name-status."""
    if old == new:
        return ""
    return output(top, "-c", "core.quotePath=false", "diff-tree", "-r", "--no-renames", "--no-color",
                  "--no-ext-diff", "--no-textconv", form, old, new, env=env)


def rows(text):
    return [line.split("\t") for line in text.split("\n") if line]


def changes(top, env, before, after):
    """Return one line per difference between two records."""
    lines = []
    if before[0] != after[0]:
        lines.append(f"commit {before[0]} -> {after[0]}")
    for label, old, new in (("staged", before[1], after[1]), ("working", before[2], after[2])):
        lines += [f"{label} {status}\t{path}" for status, path in rows(diff(top, env, old, new, "--name-status"))]
    return lines


def direct(top, env, before, after):
    """Return the lines to print for the change between two records, and whether it fits a direct edit."""
    lines = changes(top, env, before, after)
    if not lines:
        return ["unchanged"], True
    over = []
    if before[0] != after[0]:
        over.append("the commit moved")
    if before[1] != after[1]:
        over.append("the staged tree changed")
    files = rows(diff(top, env, before[2], after[2], "--name-status"))
    words = {"A": "is new", "D": "is deleted", "T": "changed its type"}
    over += [f"{path} {words.get(status, 'changed in another way')}" for status, path in files if status != "M"]
    added = deleted = 0
    for plus, minus, path in rows(diff(top, env, before[2], after[2], "--numstat")):
        if plus == "-":
            over.append(f"{path} is binary")
        else:
            added += int(plus)
            deleted += int(minus)
    if len(files) > DIRECT_FILES:
        over.append(f"{len(files)} files changed")
    if added > DIRECT_LINES:
        over.append(f"{added} lines added")
    if deleted > DIRECT_LINES:
        over.append(f"{deleted} lines deleted")
    if over:
        lines.append(f"over the direct-edit limit ({DIRECT_LIMIT}; existing files only; nothing staged or committed):")
        lines += [f"  {reason}" for reason in over]
        lines.append("Undo your edit, then use the full flow.")
        return lines, False
    lines.append(f"within the direct-edit limit ({DIRECT_LIMIT}). This change: files {len(files)}, lines +{added} -{deleted}")
    lines.append(diff(top, env, before[2], after[2], "--patch").rstrip("\n"))
    return lines, True


def is_record(commit, staged, working):
    object_id = re.compile(r"[0-9a-f]{40}([0-9a-f]{24})?")
    return ((commit == "unborn" or object_id.fullmatch(commit))
            and object_id.fullmatch(staged) and object_id.fullmatch(working))


def main():
    args = [arg for arg in sys.argv[1:] if arg != "--large"]
    large = "--large" in sys.argv[1:]
    code = 0
    try:
        if len(args) == 3 and args[0] == "record":
            lines = record(args[1], args[2], large)[2]
        elif len(args) == 6 and args[0] in ("changes", "direct") and is_record(*args[3:]):
            top, env, after = record(args[1], args[2], large)
            if args[0] == "changes":
                lines = changes(top, env, args[3:], after) or ["unchanged"]
            else:
                lines, fits = direct(top, env, args[3:], after)
                code = 0 if fits else 4
        else:
            print(USAGE, file=sys.stderr)
            return 64
    except TooLarge as error:
        sys.stderr.buffer.write(os.fsencode(f"{error}\n"))
        return 3
    except (Failed, OSError) as error:
        sys.stderr.buffer.write(os.fsencode(f"tree-state: {error}\n"))
        return 1
    sys.stdout.buffer.write(os.fsencode("\n".join(lines) + "\n"))
    return code


if __name__ == "__main__":
    sys.exit(main())
