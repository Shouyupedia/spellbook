#!/usr/bin/env python3
"""Record the state of a Git working tree, or list what changed since a record.

Usage: tree-state.py record <root> <dir> [--large]
       tree-state.py changes <root> <dir> <commit> <staged> <working> [--large]
  <root>  the working tree
  <dir>   the run's exchange directory. The objects and index files of a record
          go there, so the repository's object store and index stay as they are.

record prints three lines: the commit, or "unborn" in a repository with no
commit yet; the tree of what is staged; and the tree of the working tree,
untracked files and file modes included. It does not cover files matched by
.gitignore, edits inside submodules, or line-ending-only changes Git
normalizes. No filter driver of the repository runs, such as the one of Git
LFS: a file that a driver handles is recorded as it is on disk.

changes takes the three lines of an earlier record made with the same <dir>,
records the state again, and prints "unchanged" or one line per change:
  commit <old> -> <new>
  staged <status> <path>
  working <status> <path>
<status> is Git's letter: A added, D deleted, M content or mode changed, T type
changed.

A record copies the files Git has no object for yet into <dir>/objects. It
counts every file that can be one: untracked, modified, handled by a filter
driver, or marked assume-unchanged or skip-worktree, which hides a change from
Git. When they hold more than 1 GB it copies nothing and exits with 3, unless
--large is given.

Exit codes:
  0   done
  1   failed, with the reason on stderr: what it printed is not a record
  3   more than 1 GB to copy: do what the message on stderr says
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
USAGE = """usage: tree-state.py record <root> <dir> [--large]
       tree-state.py changes <root> <dir> <commit> <staged> <working> [--large]"""


class Failed(Exception):
    """A record could not be made; the message says why."""


class TooLarge(Exception):
    """A record would copy more than the limit; the message says what to do."""


def git(root, *args, env=None, stdin=None):
    try:
        return subprocess.run(["git", "-C", root, *args], capture_output=True, env=env, input=stdin)
    except OSError as error:
        raise Failed(f"cannot run git: {error}")


def output(root, *args, env=None, stdin=None):
    """Return what a git command prints, as text that keeps any byte of a path."""
    result = git(root, *args, env=env, stdin=stdin)
    if result.returncode != 0:
        reason = os.fsdecode(result.stderr).strip()
        raise Failed(reason or f"git {args[0]} exited with {result.returncode}")
    return os.fsdecode(result.stdout)


def line(text):
    """Return one line of git output without its terminator; a path may itself end in a newline."""
    return text[:-1] if text.endswith("\n") else text


def git_path(top, name):
    """Return the absolute path of a file in the repository's Git directory."""
    return os.path.join(top, line(output(top, "rev-parse", "--git-path", name)))


def head_commit(top):
    """Return the commit HEAD names, or "unborn" where its branch does not exist yet."""
    head = git(top, "rev-parse", "--verify", "-q", "HEAD^{commit}")
    if head.returncode == 0:
        return os.fsdecode(head.stdout).strip()
    # Git also finds no commit behind a broken or unreadable ref, so check that the branch is absent.
    branch = git(top, "symbolic-ref", "-q", "HEAD")
    if branch.returncode == 0:
        ref = line(os.fsdecode(branch.stdout))
        if git(top, "show-ref", "--verify", "-q", ref).returncode == 1:
            return "unborn"
    raise Failed("HEAD does not name a commit, and its branch is not one without commits")


def filter_drivers(top):
    """Return the names of the filter drivers that the repository's configuration gives a command."""
    result = git(top, "config", "-z", "--get-regexp", r"^filter\..*\.(clean|process)$")
    if result.returncode not in (0, 1):
        raise Failed(os.fsdecode(result.stderr).strip() or "git config failed")
    names = set()
    for entry in os.fsdecode(result.stdout).split("\0"):
        key, _, command = entry.partition("\n")
        if command:
            names.add(key[len("filter."):].rsplit(".", 1)[0])
    return names


def without_filters(env, drivers):
    """Return env with configuration that gives none of the filter drivers a command."""
    env = dict(env)
    count = int(env.get("GIT_CONFIG_COUNT") or 0)
    for name in sorted(drivers):
        for key, value in (("clean", ""), ("process", ""), ("required", "false")):
            env[f"GIT_CONFIG_KEY_{count}"] = f"filter.{name}.{key}"
            env[f"GIT_CONFIG_VALUE_{count}"] = value
            count += 1
    env["GIT_CONFIG_COUNT"] = str(count)
    return env


def alternate(path):
    """Return path as an entry of GIT_ALTERNATE_OBJECT_DIRECTORIES; quoted, a ':' in it does not end the entry."""
    return '"' + path.replace("\\", "\\\\").replace('"', '\\"') + '"'


def megabytes(size):
    return round(size / 10 ** 6)


def files_to_copy(top, env, drivers):
    """Return (size, path) of each file a record may have to copy, largest first."""
    listing = output(top, "ls-files", "-z", "-v", "--cached", "--others", "--modified", "--exclude-standard", env=env)
    tags = {}
    for entry in listing.split("\0"):
        if entry:
            tags.setdefault(entry[2:], set()).add(entry[0])
    # Git has the object of a file whose only tag is H: tracked, not modified, not flagged.
    names = {name for name, found in tags.items() if found != {"H"}}
    if drivers:
        # A record takes a file that a filter driver handles as it is on disk, which Git never stored.
        fields = output(top, "check-attr", "-z", "--stdin", "filter", env=env,
                        stdin=os.fsencode("\0".join(tags))).split("\0")
        names |= {name for name, driver in zip(fields[0::3], fields[2::3]) if driver in drivers}
    found = []
    for name in names:
        try:
            info = os.lstat(os.path.join(top, name))
        except OSError:
            # A deleted file is listed as modified, and a sparse checkout leaves files out.
            continue
        if stat.S_ISREG(info.st_mode):
            found.append((info.st_size, name))
    return sorted(found, reverse=True)


def too_large(files, total, objects):
    noun = "file" if len(files) == 1 else "files"
    lines = [f"tree-state: a record may copy up to {megabytes(total)} MB into {objects}.",
             f"Git may have no object yet for {len(files)} {noun}: untracked, modified, handled by a filter",
             "driver, or marked assume-unchanged or skip-worktree. The largest:"]
    lines += [f"  {megabytes(size):>8} MB  {name}" for size, name in files[:5]]
    lines += ["Nothing was copied. Ask the user whether to go on, or to ignore the files first",
              "(.gitignore or .git/info/exclude). To go on, run this again with --large, and pass",
              "--large for the rest of the run."]
    return TooLarge("\n".join(lines))


def record(root, exchange, large):
    """Return the top of the working tree, the environment that reaches its objects, and the three hashes."""
    if not os.path.isdir(exchange):
        raise Failed(f"no such directory: {exchange}")
    top = line(output(root, "rev-parse", "--show-toplevel"))
    objects = os.path.join(os.path.abspath(exchange), "objects")
    # A filter driver is a program of the repository, and can write into its .git: none runs here.
    drivers = filter_drivers(top)
    quiet = without_filters(os.environ, drivers)
    files = files_to_copy(top, quiet, drivers)
    total = sum(size for size, _ in files)
    if total > LIMIT_BYTES and not large:
        raise too_large(files, total, objects)
    os.makedirs(objects, exist_ok=True)
    # New objects go to the exchange directory; the repository's own are read through the alternate.
    env = dict(quiet, GIT_OBJECT_DIRECTORY=objects,
               GIT_ALTERNATE_OBJECT_DIRECTORIES=alternate(git_path(top, "objects")))
    commit = head_commit(top)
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


def diff(top, env, old, new):
    """Return what git diff-tree --name-status prints for two trees."""
    if old == new:
        return ""
    return output(top, "-c", "core.quotePath=false", "diff-tree", "-r", "--no-renames", "--no-color",
                  "--no-ext-diff", "--no-textconv", "--name-status", old, new, env=env)


def rows(text):
    return [line.split("\t") for line in text.split("\n") if line]


def changes(top, env, before, after):
    """Return one line per difference between two records."""
    lines = []
    if before[0] != after[0]:
        lines.append(f"commit {before[0]} -> {after[0]}")
    for label, old, new in (("staged", before[1], after[1]), ("working", before[2], after[2])):
        lines += [f"{label} {status}\t{path}" for status, path in rows(diff(top, env, old, new))]
    return lines


def is_record(commit, staged, working):
    object_id = re.compile(r"[0-9a-f]{40}([0-9a-f]{24})?")
    return ((commit == "unborn" or object_id.fullmatch(commit))
            and object_id.fullmatch(staged) and object_id.fullmatch(working))


def main():
    args = [arg for arg in sys.argv[1:] if arg != "--large"]
    large = "--large" in sys.argv[1:]
    try:
        if len(args) == 3 and args[0] == "record":
            lines = record(args[1], args[2], large)[2]
        elif len(args) == 6 and args[0] == "changes" and is_record(*args[3:]):
            top, env, after = record(args[1], args[2], large)
            lines = changes(top, env, args[3:], after) or ["unchanged"]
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
    return 0


if __name__ == "__main__":
    sys.exit(main())
