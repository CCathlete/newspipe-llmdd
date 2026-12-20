# Git instructions

## Child repo: pull before every commit

`.LLMDD/` is its own child git repo. Every commit in the child repo MUST be
preceded by a pull whenever the child repo has a remote:

```sh
if git -C .LLMDD remote | grep -q .; then git -C .LLMDD pull --rebase; fi
git -C .LLMDD add <paths>
git -C .LLMDD commit -m "<message>"
```

- Pull first so the child repo is always in sync with its remote.
- No remote (`git -C .LLMDD remote` prints nothing) → skip the pull and
  commit.
- Never commit `.LLMDD` artifacts in the parent repo.
- Never push from any repo — the Designer pushes.

## Push protocol: a parent push publishes both repos

`git push` in the parent publishes both repos. The parent's local
pre-push hook (`.git/hooks/pre-push`, untracked) pushes `.LLMDD` to
`origin main` first and aborts the parent push when that fails, then
chains any global pre-push hook so the AI-push block stays in effect.
Fresh clones install it by saving this file as `.git/hooks/pre-push`
and running `chmod +x`:

```sh
#!/usr/bin/env bash
set -uo pipefail
root="$(git rev-parse --show-toplevel)"
child="$root/.LLMDD"
if [ -e "$child/.git" ] && git -C "$child" remote | grep -q .; then
  echo "pre-push: pushing .LLMDD main to its remote" >&2
  if ! git -C "$child" push origin main; then
    echo "pre-push: .LLMDD push failed; aborting the parent push" >&2
    exit 1
  fi
fi
global_hooks="$(git config --global --get core.hooksPath || true)"
if [ -n "$global_hooks" ] && [ -x "$global_hooks/pre-push" ]; then
  exec "$global_hooks/pre-push" "$@"
fi
exit 0
```

`.LLMDD` has exactly one branch, `main`. Never enable submodule
recursion in a parent push (`push.recurseSubmodules`,
`submodule.recurse=true` or `--recurse-submodules=on-demand`): it tries
to push the submodule's `main` to a branch named after the parent branch
and fails with `fatal: src refspec '<parent-branch>' must name a ref`.
The hook pushes the child explicitly, so the parent push itself stays
non-recursive.

Agents never push - the global pre-push hook blocks them; this rule is
for the Designer's interactive push.
