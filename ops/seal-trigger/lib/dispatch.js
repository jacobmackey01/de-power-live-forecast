// Starts the two seal workflows on main through GitHub's workflow_dispatch API.
// A dispatched run starts at once. It does not wait in the queue for scheduled
// runs, which by December 2026 was running 10 to 14 hours late.
//
// Each workflow still decides everything itself: whether tomorrow needs sealing
// (seal_guard), when to seal (seal_wait, with skip_wait=false), and whether the
// gate is still open. A dispatch for a day that is already sealed does nothing.

const REPO = "jacobmackey01/de-power-live-forecast";
const WORKFLOWS = ["predict.yml", "predict-v2.yml"];
const API = "https://api.github.com";

const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

async function dispatch(token, workflow, inputs) {
  const response = await fetch(`${API}/repos/${REPO}/actions/workflows/${workflow}/dispatches`, {
    method: "POST",
    headers: {
      Accept: "application/vnd.github+json",
      Authorization: `Bearer ${token}`,
      "X-GitHub-Api-Version": "2022-11-28",
      "User-Agent": "de-power-seal-trigger",
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ ref: "main", inputs }),
  });
  const text = response.status === 204 ? "" : await response.text();
  return { status: response.status, text: text.slice(0, 300) };
}

async function dispatchWithRetry(token, workflow, finalAttempt) {
  let inputs = { skip_wait: "false", final_attempt: String(finalAttempt) };
  let last;
  for (let attempt = 1; attempt <= 3; attempt++) {
    last = await dispatch(token, workflow, inputs);
    if (last.status === 204) return { workflow, ok: true, attempt, inputs };
    // Until the final_attempt input is on main, GitHub refuses it by name.
    // A plain dispatch still seals; it is just treated as a final attempt.
    if (last.status === 422 && /final_attempt/.test(last.text) && "final_attempt" in inputs) {
      inputs = { skip_wait: "false" };
      continue;
    }
    // Other client errors (bad token, missing permission) will not fix themselves.
    if (last.status >= 400 && last.status < 500 && last.status !== 429) break;
    await sleep(5000 * attempt);
  }
  return { workflow, ok: false, status: last.status, error: last.text, inputs };
}

export async function handle(request, response, finalAttempt) {
  const secret = process.env.CRON_SECRET;
  if (!secret || request.headers.authorization !== `Bearer ${secret}`) {
    return response.status(401).json({ ok: false, error: "unauthorized" });
  }
  const token = process.env.GITHUB_TOKEN;
  if (!token) {
    console.error("GITHUB_TOKEN is not set");
    return response.status(500).json({ ok: false, error: "GITHUB_TOKEN is not set" });
  }
  const results = [];
  for (const workflow of WORKFLOWS) {
    results.push(await dispatchWithRetry(token, workflow, finalAttempt));
  }
  const ok = results.every((r) => r.ok);
  const line = JSON.stringify({ finalAttempt, ok, results });
  if (ok) console.log(line);
  else console.error(line);
  return response.status(ok ? 200 : 502).json({ ok, results });
}
