<!-- Fuller template with estimation fields: templates/PR-BODY.md -->

## What

<!-- One or two sentences: what this change does and why. -->

## Verification

<!-- Paste actual results, not intentions. -->

- [ ] `python3 -m unittest discover -s tests -v` — result:
- [ ] `python3 scripts/secret_scan.py .` — clean
- [ ] `python3 scripts/validate_repo.py` — passed (catalog regenerated
      with `python3 scripts/build_catalog.py` if contents changed)
- [ ] README skill count + skills/README.md table updated (if skills
      added/removed)
- [ ] CHANGELOG.md Unreleased entry added
- [ ] No personal data, no project-specifics, no secrets in the diff
- [ ] Unverified parts labelled as unverified below

## Remainder / unverified

<!-- What is not done or could not be verified here, and why. -->
