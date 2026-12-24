# Paid-transit progress

## Credit-exposure milestone
- Fresh branch `pr/credit-exposure-experiment` from fetched `origin/master`
  `839129f0dcb65d49e2554894580f00cb7ac037be`; ahead/behind 0/0.
- Inspected existing modules and open PRs; no equivalent credit-policy comparison found.
- RED: new boundary contract tests executed before implementation; one discovery
  import error (`ModuleNotFoundError: credit_exposure`), exit 1.
- GREEN: 83 scoped tests, six new methods, 48 boundary scenarios; 99% branch-inclusive
  coverage. CLI independently parsed all 48 rows; conservation 80 throughout.
- Fresh-context review APPROVED; added its requested aggregate-neighbor-limit test.
  Cross-family identity unavailable (`tier/delegation`); true cross-family gate pending.
- README and CI include the module; no existing production module modified.
- Published implementation `ab2f6b26033daf094973dae4beefcbd4c06eb0bd` with atomic
  push, verified remote SHA; draft PR #830 targets `master`. No merge.
- Candidate model only; policy selection and distributed guarantees remain undecided.

# Durable offline ledger progress

- Base: github/master `91376acf`; own worktree `paid-transit-durable`.
- Draft #678 opened at RED commit `2dfa8383`; no merge requested or performed.
- SQLite alternative and deterministic real-file process tests implemented.
- Existing quote, consent and in-memory ledger APIs unchanged.
- Scoped result: 30 tests OK; all four modules 100% branch-inclusive coverage.
- Workflow includes durable_ledger and retains the 80% floor.
- Compileall and diff whitespace check passed.
- REPORT.md records exact evidence and limitations; README records decisions.
- Remaining: independent cross-family review and physical storage fault testing
  if stronger durability claims are desired. Process kill is not power failure.
- Test credit only: no Cashu, funds, authentication, RF, or delivery claims.
