# Contributing

For humans and agents adding to this repo:

1. **Reusable + generalized.** No personal data, no one project's specifics,
   no preferences presented as universal — mark per-user choices as examples
   to re-agree.
2. **No secrets, ever.** Run `python3 scripts/secret_scan.py .` before
   committing; CI runs it too. Credentials belong in secure storage / env,
   referenced by name only.
3. **Tested.** Code ships with stdlib `unittest` tests in `tests/`; docs and
   skills state how they were verified or label claims unverified.
4. **Small and clear.** One tool/skill per folder, README or SKILL.md with
   when-to-use up top, `--help` that actually helps.
5. **Record decisions** in the PR body (template in `templates/PR-BODY.md`):
   what, why, verification, remainder.
