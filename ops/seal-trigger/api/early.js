// 05:00-05:59 UTC (Vercel Hobby fires anywhere in the hour). The runs wait for
// the seal windows (07:30 and 07:40 Berlin). A failure here records no miss
// while the gate is open: the backup dispatch two hours later retries.
import { handle } from "../lib/dispatch.js";

export default function handler(request, response) {
  return handle(request, response, false);
}
