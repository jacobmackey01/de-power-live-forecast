# Seal trigger

A small Vercel project that starts the two seal workflows every morning from
outside GitHub. GitHub's scheduled runs were starting 10 to 14 hours late in
December 2026, after the 12:00 Berlin gate, so 11, 12 and 13 December were
missed by both models. A `workflow_dispatch` request starts a run at once.

| Path | Vercel cron (UTC) | Fires (Hobby: anywhere in the hour) | Dispatches |
|---|---|---|---|
| `/api/early` | `0 5 * * *` | 06:00–07:00 Berlin in winter, 07:00–08:00 in summer | `predict.yml` and `predict-v2.yml`, `skip_wait=false`, `final_attempt=false` |
| `/api/backup` | `0 7 * * *` | 08:00–09:00 Berlin in winter, 09:00–10:00 in summer | the same, `final_attempt=true` |

The workflows decide everything else. Each run checks whether tomorrow still
needs sealing, waits for its seal window (07:30 for v1, 07:40 for v2), and
refuses to seal after the gate. A dispatch for a day that is already sealed
does nothing. If the early run fails, it records no miss while the gate is
open. The backup dispatch allows v1 to record a miss on failure. In v2,
`final_attempt=true` enables extended retries for input failures. No v2
prediction run records a miss before the auction closes. The three GitHub
crons stay in place. See [seal timing](../../docs/seal-timing.md).

Vercel does not retry a failed cron call, so the function retries each
dispatch up to three times itself.

## Setup

Environment variables, set in the Vercel project (Production):

- `GITHUB_TOKEN`: a fine-grained personal access token with access to
  `jacobmackey01/de-power-live-forecast` only, permission **Actions: Read and
  write**. Set its expiry after the phase-2 report (2027-03-03).
- `CRON_SECRET`: a random string of at least 16 characters. Vercel sends it
  with each cron call, and the function refuses any call without it.

Redeploy after changing either variable.

## Checking it

Vercel dashboard → project → Settings → Cron Jobs shows both jobs, a **Run**
button and logs. Running `/api/early` by hand is safe: if tomorrow is already
sealed, both workflows exit after the guard.
