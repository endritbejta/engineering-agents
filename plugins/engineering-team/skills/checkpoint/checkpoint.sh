#!/bin/sh
# Snapshots of the working tree, kept inside the repository's .git folder.
# checkpoint.ps1 is the same for Windows without Git Bash; tests/checkpoint.py
# runs both.
#
#   save [label]              snapshot tracked and untracked files (not ignored ones)
#   list                      show snapshots, newest first
#   changed <id> [path...]    files that differ from a snapshot or commit now,
#                             leaving out the given paths
#   restore <id> [--approved] without --approved: only show what would change
#   prune <days>              show snapshots older than that; deletes nothing
#   delete <id>...            delete exactly these snapshots
#
# Rules that keep restore safe. Do not relax them without a test:
#   - Staged changes, commits, branches and the stash are never touched.
#   - Nothing is changed until a copy of the current files is proven to exist.
#   - Only files that differ are written or deleted.
#   - If something that is not in that copy is in the way, it refuses.
# Submodules and other repositories inside this one are left out everywhere.
set -eu
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE GIT_PREFIX GIT_OBJECT_DIRECTORY GIT_LITERAL_PATHSPECS

refs=refs/engineering-team/checkpoints
tab=$(printf '\t')
index=
die() { echo "checkpoint: $*" >&2; exit 1; }

top=$(git rev-parse --show-toplevel 2>/dev/null) || die "not a git repository"
cd "$top" || die "cannot open $top"
[ "$(git config --bool core.sparseCheckout || true)" != true ] || die "sparse checkouts are not supported"
index="$(git rev-parse --absolute-git-dir)/engineering-team-index.$$"
safety= # set while a restore is changing files
clean() { rm -f "$index" "$index.lock" "$index.list" "$index.found"; }
interrupted() {
  [ -z "$safety" ] || echo "checkpoint: interrupted part way. The files from before are saved as $safety; go back with: restore $safety" >&2
  exit 130
}
trap clean EXIT
trap interrupted HUP INT TERM

g() { GIT_INDEX_FILE="$index" git "$@"; }
no_repos() { sed "/^160000 /d"; }

# Every function below is called as x=$(f) || exit 1. bash turns "set -e" off
# inside $( ), so each step has to stop by itself.

# Prints the tree of the working files as they are now, and leaves it in the
# separate index. The real index is copied by content only: its cached file
# times and its skip-worktree and assume-unchanged marks can hide edits.
snapshot() { # [tree to start from instead of the real index]
  clean
  git ls-files --stage > "$index.list" || die "could not read the index"
  if [ $# -gt 0 ]; then
    g read-tree "$1" || die "could not read the checkpoint"
  else
    no_repos < "$index.list" | g update-index --index-info || die "could not read the index"
  fi
  problem=$(g -c advice.addEmbeddedRepo=false -c core.safecrlf=false add -A . 2>&1 >/dev/null) || die "could not read all files: $problem"
  g ls-files --stage | sed -n "s/^160000 \([0-9a-f]*\) [0-3]$tab/0 \1$tab/p" | g update-index --index-info || die "could not leave out nested repositories"
  g write-tree || die "could not write the snapshot"
}

save() { # label
  tree=$(snapshot) || exit 1
  head=$(git rev-parse -q --verify 'HEAD^{commit}' || true)
  commit=$(GIT_AUTHOR_NAME=checkpoint GIT_AUTHOR_EMAIL=checkpoint@localhost \
    GIT_COMMITTER_NAME=checkpoint GIT_COMMITTER_EMAIL=checkpoint@localhost \
    git commit-tree --no-gpg-sign "$tree" ${head:+-p "$head"} -m "$1" -m "folder: $top") || die "could not save"
  id="$(date -u +%Y%m%d-%H%M%S)-$(git rev-parse --short=7 "$commit")" || die "could not save"
  git update-ref "$refs/$id" "$commit" || die "could not save"
  [ "$(git rev-parse -q --verify "$refs/$id^{tree}")" = "$tree" ] || die "could not save"
  echo "$id"
}

compare() { # tree, tree, options...
  from=$1; to=$2; shift 2
  git -c core.quotePath=false diff --no-ext-diff --no-color --no-renames --ignore-submodules=all "$@" "$from" "$to" --
}

# Lists what a restore would have to overwrite without having a copy. Goes down
# each path that has to be created and reports the first thing that is on disk
# but not in the snapshot of now. When in doubt it reports.
in_the_way() { # target tree, now tree
  compare "$1" "$2" --name-only -z --diff-filter=D > "$index.list" || return 1
  GIT_INDEX_FILE="$index" GIT_LITERAL_PATHSPECS=1 xargs -0 sh -c '
    for path do
      rest=$path part=
      while :; do
        case "$rest" in */*) ;; *) break ;; esac
        part=${part:+$part/}${rest%%/*} rest=${rest#*/}
        if [ -L "$part" ] || { [ -e "$part" ] && [ ! -d "$part" ]; }; then
          git ls-files --error-unmatch -- "$part" >/dev/null 2>&1 || printf "%s\n" "$part"
          continue 2
        fi
        [ -e "$part" ] || continue 2
        if [ -e "$part/.git" ]; then printf "%s (a repository of its own)\n" "$part"; continue 2; fi
      done
      if [ -L "$path" ] || { [ -e "$path" ] && [ ! -d "$path" ]; }; then printf "%s\n" "$path"
      elif [ -d "$path" ]; then git ls-files --others -- "$path" || exit 255
      fi
    done' sh < "$index.list" > "$index.found" || return 1
  sort -u "$index.found"
}

command=${1:-}
[ $# -eq 0 ] || shift
case "$command" in
  save)
    save "${*:-checkpoint}"
    ;;
  list)
    git for-each-ref --sort=-refname --format='%(refname:lstrip=3)  %(contents:subject)' "$refs"
    ;;
  prune)
    days=${1:-}
    case "$days" in '' | *[!0-9]* | ??????*) die "prune needs a number of days, up to 99999" ;; esac
    while [ "${days#0}" != "$days" ] && [ -n "${days#0}" ]; do days=${days#0}; done # 08 is not octal
    cutoff=$(($(date +%s) - days * 86400))
    old=$(git for-each-ref --sort=refname --format='%(committerdate:unix) %(refname:lstrip=3)  %(contents:subject)' "$refs" |
      while read -r when rest; do [ "$when" -gt "$cutoff" ] || printf '%s\n' "$rest"; done)
    [ -n "$old" ] || { echo "No checkpoints older than $1 days."; exit 0; }
    printf '%s\n' "$old"
    echo "Nothing was deleted. To delete exactly these: delete $(printf '%s\n' "$old" | sed 's/ .*//' | tr '\n' ' ' | sed 's/ $//')"
    ;;
  delete)
    [ $# -ge 1 ] || die "delete needs one or more checkpoint ids"
    for id in "$@"; do # all of them have to exist before any is deleted
      # the exact name only: rev-parse would also accept <id>^0 and the like
      git show-ref --verify --quiet "$refs/$id" || die "nothing was deleted: no checkpoint called '$id'"
    done
    for id in "$@"; do
      git update-ref -d "$refs/$id" || die "could not delete $id"
      echo "Deleted $id"
    done
    ;;
  changed)
    [ $# -ge 1 ] || die "changed needs a checkpoint or commit"
    base=$(git rev-parse -q --verify "$refs/$1^{commit}" || git rev-parse -q --verify "$1^{commit}") || die "no checkpoint or commit called '$1'"
    shift
    count=$#
    while [ "$count" -gt 0 ]; do
      path=${1%/}; shift; count=$((count - 1))
      case "$path" in '' | . | ./ | /*) die "'$path' would leave out everything; give paths relative to the repository root" ;; esac
      set -- "$@" ":(exclude,top,literal)${path#./}"
    done
    now=$(snapshot) || exit 1
    git -c core.quotePath=false diff --no-ext-diff --no-color --name-status --no-renames --ignore-submodules=all "$base" "$now" -- . "$@"
    ;;
  restore)
    [ $# -ge 1 ] || die "restore needs a checkpoint id"
    target=$(git rev-parse -q --verify "$refs/$1^{tree}") || die "no checkpoint called '$1'"
    now=$(snapshot) || exit 1
    blocked=$(in_the_way "$target" "$now") || die "could not check what is in the way"
    if [ -n "$blocked" ]; then
      echo "checkpoint: refused, nothing was changed. These are in the way and in no backup, because git ignores them or they belong to another repository:" >&2
      echo "$blocked" >&2
      echo "Ask the user to move them first." >&2
      exit 1
    fi
    if [ "${2:-}" != --approved ]; then
      echo "Restoring $1 would undo these changes (A = file would be deleted, D = file would come back):"
      compare "$target" "$now" --name-status
      saved_in=$(git log -1 --format=%b "$refs/$1" | sed -n 's/^folder: //p')
      [ "$saved_in" = "$top" ] || echo "Note: this checkpoint was made in another folder: $saved_in"
      echo "Nothing was changed. After the user approves, run it again with --approved."
      exit 3
    fi
    copy=$(save "before restoring $1") || die "nothing was changed: could not save the current files first"
    [ "$(git rev-parse -q --verify "$refs/$copy^{tree}")" = "$now" ] || die "nothing was changed: files are being edited right now"
    safety=$copy
    stop() { die "stopped part way: $*. The files from before are saved as $safety; go back with: restore $safety"; }
    compare "$target" "$now" --name-only -z --diff-filter=A | xargs -0 rm -f -- || stop "could not delete a file"
    clean
    g read-tree "$target" || stop "could not read the checkpoint"
    compare "$target" "$now" --name-only -z --diff-filter=DMT | g checkout-index --force -z --stdin || stop "could not write a file"
    after=$(snapshot "$target") || stop "could not check the result"
    [ "$after" = "$target" ] || stop "the files do not match the checkpoint"
    echo "Restored $1 and checked it. The files from before are saved as $safety; go back with: restore $safety"
    safety=
    was=$(git rev-parse -q --verify "$refs/$1^" || true)
    head=$(git rev-parse -q --verify 'HEAD^{commit}' || true)
    [ "$was" = "$head" ] || echo "Note: commits made since then are still on the branch (it was at ${was:-no commit}, now $head)."
    ;;
  *) die "use: save [label] | list | changed <id> [path...] | restore <id> [--approved] | prune <days> | delete <id>..." ;;
esac
