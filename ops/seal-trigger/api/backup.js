// 07:00-07:59 UTC, after the early run has sealed or failed. Does nothing if
// tomorrow is already sealed. If this run cannot seal either, it records the
// miss, as any manual run does.
import { handle } from "../lib/dispatch.js";

export default function handler(request, response) {
  return handle(request, response, true);
}
