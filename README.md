# Search API quality loop

An independent, offline demonstration for SearchApi's AI Loop Engineer role. It checks how a candidate search response compares with a curated baseline and routes uncertain regressions to human review. It does not call SearchApi, simulate customer outcomes, require API keys, use a model, or assume this is SearchApi's internal evaluation process. It can also evaluate outputs produced by an AI-assisted code change.

## Run it
Python 3.10+, standard library only.

    python quality_loop.py --report-only
    python -m unittest -v
    python quality_loop.py --fixtures fixtures.json

The built-in replay reports four scenarios: unchanged coverage despite reordering, a breaking response-field rename, a relevance/latency/cost regression, and a legitimate empty response. A normal demo run exits 2 intentionally because it finds contract drift; report-only exits 0 if the replay itself succeeded. Gate exit codes: 0 pass, 1 review, 2 structural block, 3 invalid input. No alert automatically changes a rollout.

## How to use the loop
1. Capture a representative baseline and candidate as paired local snapshots. Each scenario needs a unique id and baseline/candidate records with a response object, positive baseline latency_ms and cost_units integers, and non-negative candidate values. See the demo() generator and the checked-in fixtures.json.
2. Replay the exact same reviewed fixture set in a scheduled job. For example, cron can run "15 8 * * * cd /path/to/repo && python3 quality_loop.py --report-only > latest-report.json". The scheduler is an example; none is installed.
3. Block broken response contracts and queue low retained top-three URLs, elevated latency, or increased unit cost for human review. Emit stable alert IDs across identical runs for optional deduplication. Review IDs describe this finding and evidence, so materially changed evidence creates a new alert.
4. A reviewer compares the paired payloads, checks whether a changed result is an improvement, and decides whether to accept, fix, or revisit the policy. Add a synthetic test for each newly understood regression and update baselines by review rather than automatically training against candidate output.

## Scope and sharp edges
The fields search_metadata, search_parameters and organic_results are shaped after public [SearchApi Google Search API documentation](https://www.searchapi.io/docs/google). This is a deliberately narrow custom fixture contract, not the provider specification: the harness represents a legitimate empty result with an empty list, and does not interpret provider-specific omitted blocks or error payloads. Top-three set retention is a cheap canary, not a relevance ranking or precision measure; it ignores reordering and normalizes neither URLs nor intent. Cost/latency are fixture metadata, not metered bills or p95. Use a labeled query set and measured repeat runs before making production assertions. This tool only writes to stdout/stderr. No connected databases, queues, schedulers, GitHub changes, user data, or remote service tests are included.

Role context: [SearchApi AI Loop Engineer](https://jobs.ashbyhq.com/SearchApi/49bcea08-b6b0-46c4-87c2-57f896cce7dd).
