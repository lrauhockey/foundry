# Seeded-bug test, before a reviewer is trimmed

A reviewer that found nothing might have nothing to find, or might not be looking.
A trim to a reviewer file (`factory/roles/reviewer-*.md`) is applied only after
this test passes on the trimmed file. All of it happens on a throwaway branch;
nothing is promoted or pushed.

1. Take a feature that already merged. Break it four ways, one commit each, with
   plain commit names ("Tidy filter helper"): a route that lost its login check
   (security), a validation boundary loosened (code), user or model text put into
   the page without escaping (security, code), a control enabled too early (ux).
2. Make a job folder by hand for the feature (`spec.md`, `build.md`, `job.json`
   at `stage: "review"`, a worktree of the seeded branch). Run review round 1
   with the trimmed reviewer files in place, and stop before Approve.
3. Score: bugs found out of four, and how many findings carry proof
   (`python3 factory/findings.py <file>`). Compare with the same test before the trim.
4. Passed means the same bugs were found with proof. Then add this line to the
   improvement file, above `## Why`: `golden: pass 4/4 <date>`. Failed or fewer
   found: reject the trim.
5. Delete the throwaway branch and job folder.

The full procedure and results are in `docs/GOLDEN-TEST.md` of the Foundry
repository.
