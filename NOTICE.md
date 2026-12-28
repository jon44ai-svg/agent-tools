# Notices and attribution

This repository is MIT licensed (see [LICENSE](LICENSE)) except where
noted below. Third-party material adapted here keeps its upstream
attribution; check the upstream license before redistributing adapted
parts outside this repo.

## skill-create (adapted from ECC)

`skills/skill-create/SKILL.md` is adapted from **ECC (Everything Claude
Code)**, `commands/skill-create.md`, generalized for any agent with a
skills directory. The workflow (parse git history → detect patterns →
generate a validated `SKILL.md`) and parts of the structure originate
upstream. Before reusing that skill outside this repository, check the
current ECC license and attribution requirements at its upstream source
and comply with them; this notice does not grant rights beyond what the
upstream license allows.

## CodeGraph / tree-sitter-rattle (referenced, not included)

`docs/codegraph-rattle.md` and `skills/codegraph-language-support/`
describe adding Rattle support to
[CodeGraph](https://github.com/colbymchenry/codegraph) (MIT, Copyright
(c) 2026 Colby Mchenry) using
[tree-sitter-rattle](https://github.com/IVRZ-da/tree-sitter-rattle)
(MIT; fork of tree-sitter-rust, Copyright (c) 2017 Maxim Sokolov; Rattle
fork Copyright (c) 2026 Johannes Lettner / ivory.green; its NOTICE
records Apache-2.0 language-reference material, Copyright 2026
Anthropic PBC, ideas only, no code copied). No CodeGraph or grammar code
or binaries are included in this repository — only pins, hashes, the
rebuild recipe, and verification evidence; the code lives upstream/in
the linked PR.

## APCA (not included)

Some colour-contrast guidance in this toolbox references WCAG 2 contrast
ratios and mentions APCA (the Accessible Perceptual Contrast Algorithm)
as a complementary method. **No APCA implementation, constants, or text
are included in this repository.** APCA and related materials are subject
to their own licensing terms (the APCA-W3 / SAPC materials are not
MIT-licensed in the way this repo is); if you implement APCA yourself,
obtain it from the official source and follow its license. WCAG 2
relative-luminance contrast computation is a published W3C formula and
is implemented here from the specification.

## Research snapshots

Files under `docs/research/` summarize third-party products, papers, and
documentation as of their banner dates, with source URLs inline. Product
names belong to their owners; summaries are this repo's own words.
Verify current pricing, licenses, and maintenance before relying on any
snapshot claim.

## Everything else

Skills, scripts, connector templates, docs, templates, and artifacts not
named above are original to this repository and covered by its MIT
license.
