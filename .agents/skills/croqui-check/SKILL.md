---
name: croqui-check
description: Check a croqui experience in isolation, including its build, assets, catalog links and playback behavior. Use before publishing a work or after changing shared components.
---

# Check a work

Read the piece's README and identify its minimum runtime, tools and
verification command. Run the checks in the selected directory. For a
committed work, exercise the same steps from a standalone copy.

```sh
piece=2026-12-12-perihelion
scratch=$(mktemp -d)
git archive --format=tar "HEAD:$piece" | tar -x -C "$scratch"
(cd "$scratch" && make check)
```

Set `piece` to the requested directory and use its documented command.
For staged changes, use the tree from `git write-tree` in place of `HEAD`.
Check for symlinks escaping the directory, absolute local paths, missing
assets and dependencies on neighboring pieces.

- For visuals, compare frames during motion and around scene boundaries.
  Check controls and framing in the actual runtime when available.
- For music, check duration, channels, peak levels and loop boundaries.
  Distinguish measurement from listening in the report.
- For combined work, verify sync at a quiet passage and a strong transient.
  For static pieces, open the primary artifact and inspect its presentation.
- Follow the catalog links. Check the recording ID against the artist's URL
  and inspect the staged paths for credentials and generated media.

Report what ran, what was observed and any hardware-dependent checks still
outstanding. Use short samples for review. Full exports are opt-in.
