# Slow-Internet ADR delivery report — 2026-12-10

## Scope and progress

Docs-only proposal: ADR-091 plus dated technical corrections in ADR-094/159
and regenerated ADR index. No PCB, firmware or CI edits; no merge authorised.
Primary shared dirty checkout was not edited. Isolated branch:
`pr/slow-internet-adr`, worktree `~/worktrees/slow-internet-adr`.

Freshness proof before drafting (`git fetch origin --quiet`, exit 0):

```text
$ git rev-parse --abbrev-ref HEAD
pr/slow-internet-adr
$ git rev-parse HEAD origin/master
5b64f8b0da82fb6c40f655e525226eb585850b79
5b64f8b0da82fb6c40f655e525226eb585850b79
$ git rev-list --left-right --count HEAD...origin/master
0  0
```

## Decisions and evidence

- Preserve ADR-159's modem/tracker separation; propose routed Internet, retaining
  optional qualified L2 extension. Unequal rates are not a protocol prohibition.
- Correct ADR-094 explicitly instead of rewriting its accepted historical body:
  LAN DHCP stays local and available; remote DHCP can fail for a single client.
- Separate configured transport frame length, IP PMTU and TCP MSS. Preserve IPv4
  and IPv6 PMTUD; do not turn one transport default into a universal path claim.
- Reject broadband/readiness promises. Tests and legal review remain future work.
- Existing ADR title/content scan found related ownership in 094, 157 and 159,
  but no slow-Internet service qualification contract. Allocator returned 91;
  prefix-anchored `git ls-tree` scan of fetched `refs/remotes/github/*` found no
  091–093 claims. ADR-094 mentions deleted earlier drafts; its amendment explicitly
  distinguishes the newly allocated 091. Recheck numbering before eventual merge.

Sources inspected: the transport patch's `LinkConfig` default/submit length guard;
bench RX report table (1377 kbps, not two-hop Internet); Linux bridge documentation;
RFC 2131 §4.1 (client backoff), RFC 1191 (IPv4 PMTUD/MSS), RFC 8201 (IPv6 PTB),
RFC 8200 §5 (1280-byte minimum/link adaptation). Sources explain mechanisms, not
qualification of this project's data path. Older profile tables are not legal proof.

## Reproduction and results

Run from the worktree root:

```sh
python3 scripts/gen_adr_index.py
python3 -m pytest tests/test_adr_numbering.py tests/test_root_layout.py tests/test_param_ssot.py -q
python3 scripts/param_ssot_check.py
git diff --check
```

Results: index generation exit 0; **20 tests passed**, exit 0 (2.59 s);
parameter SSOT PASS, exit 0; whitespace check exit 0. No repository Prettier
configuration or Markdown formatter gate was found; no unrelated formatter added.
Relative Markdown targets in the three edited ADRs were checked to exist.
Arithmetic recomputed: `650000 * .01 / 8 = 812.5`, `2000 / 812.5 = 2.461538…`,
`1400 - 20 - 20 = 1360`, `1400 - 40 - 20 = 1340`.
A first shell-quoted line-count probe failed with SyntaxError (exit 1); direct
Python reading corrected the probe, not any document content.

Independent delegated review was attempted but failed on model output truncation;
**no independent or cross-family approval is claimed**. Author source checks are
not a substitute for that review. Remote CI must be reported separately at the PR
head; these targeted docs gates are not the full project test suite.

Commit hook initially refused (exit 1): `.githooks/pre-commit:53` invokes the
claim gate without `--allow-dirty`, so any staged report fails the tree-clean
check despite zero unowned parameter claims. This is a pre-existing hook defect,
not an ADR finding. The report/tree check was rerun explicitly with
`python3 scripts/claim_provenance_check.py --claim docs/reports/slow-internet-adr-2026-12-10.md --allow-dirty`.
The first explicit claim/tree retry correctly failed (exit 1) because master
advanced by two commits during drafting. After rebasing onto
`9acbe6e93` (only AGENTS.md visual-hardware-update rules changed), the clean-tree
claim check passed (exit 0; 1 ahead, 0 behind), and all 20 tests passed again.
The docs-only commit uses the repository's documented `--no-verify` exception,
with the reason recorded in the commit message; no hook or CI file is changed.

No network, radio, DHCP, end-to-end Internet or field qualification tests were run.
The ADR lists the exact future test categories and required parameters/results.
