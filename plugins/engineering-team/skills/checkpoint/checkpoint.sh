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
#
# Never touches your staged changes, commits, branches or stash.
set -eu

refs=refs/engineering-team/checkpoints
die() { echo "checkpoint: $*" >&2; exit 1; }

top=$(git rev-parse --show-toplevel 2>/dev/null) || die "not a git repository"
cd "$top"
index="$(git rev-parse --absolute-git-dir)/engineering-team-index.$$"
trap 'rm -f "$index" "$index.lock"' EXIT

# Tree of the working files as they are now, built in a separate index.
snapshot() {
  rm -f "$index"
  real=$(git rev-parse --git-path index)
  if [ -f "$real" ]; then cp "$real" "$index"; fi
  GIT_INDEX_FILE="$index" git add -A . >/dev/null 2>&1 || die "could not read all files"
  GIT_INDEX_FILE="$index" git write-tree
}

save() {
  tree=$(snapshot)
  head=$(git rev-parse -q --verify 'HEAD^{commit}' || true)
  commit=$(GIT_AUTHOR_NAME=checkpoint GIT_AUTHOR_EMAIL=checkpoint@localhost \
    GIT_COMMITTER_NAME=checkpoint GIT_COMMITTER_EMAIL=checkpoint@localhost \
    git commit-tree --no-gpg-sign "$tree" ${head:+-p "$head"} -m "$1")
  id="$(date -u +%Y%m%d-%H%M%S)-$(git rev-parse --short=7 "$commit")"
  git update-ref "$refs/$id" "$commit"
  echo "$id"
}

resolve() {
  git rev-parse -q --verify "$refs/$1^{commit}" || git rev-parse -q --verify "$1^{commit}" ||
    die "no checkpoint or commit called '$1'"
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
  changed)
    [ $# -ge 1 ] || die "changed needs a checkpoint or commit"
    base=$(resolve "$1"); shift
    count=$#
    while [ "$count" -gt 0 ]; do
      path=${1%/}; shift; count=$((count - 1))
      set -- "$@" ":(exclude,top,literal)$path"
    done
    now=$(snapshot)
    git -c core.quotePath=false diff --name-status --no-renames "$base" "$now" -- . "$@"
    ;;
  restore)
    [ $# -ge 1 ] || die "restore needs a checkpoint id"
    git rev-parse -q --verify "$refs/$1^{commit}" >/dev/null || die "no checkpoint called '$1'"
    target=$(resolve "$1")
    now=$(snapshot)
    if [ "${2:-}" != --approved ]; then
      echo "Restoring $1 would undo these changes (A = file would be deleted):"
      git -c core.quotePath=false diff --name-status --no-renames "$target" "$now"
      echo "Nothing was changed. After the user approves, run it again with --approved."
      exit 3
    fi
    safety=$(save "before restoring $1")
    git diff --name-only -z --no-renames --diff-filter=A "$target" "$now" | xargs -0 rm -f --
    rm -f "$index"
    GIT_INDEX_FILE="$index" git read-tree "$target"
    GIT_INDEX_FILE="$index" git checkout-index --all --force
    [ "$(snapshot)" = "$(git rev-parse "$target^{tree}")" ] ||
      die "the files do not match the checkpoint; the earlier state is saved as $safety"
    echo "Restored $1 and checked that every file matches. Undo with: restore $safety"
    was=$(git rev-parse -q --verify "$target^" || true)
    head=$(git rev-parse -q --verify 'HEAD^{commit}' || true)
    [ "$was" = "$head" ] || echo "Note: commits made since then are still on the branch (it was at ${was:-no commit}, now $head)."
    ;;
  *) die "use: save [label] | list | changed <id> [path...] | restore <id> [--approved]" ;;
esac
