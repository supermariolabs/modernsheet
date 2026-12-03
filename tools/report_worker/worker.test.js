// node --test tools/report_worker/
import assert from "node:assert/strict";
import test from "node:test";
import worker, { check, fence, issue } from "./worker.js";

function setup({ cap = "100", github = 201, limiter } = {}) {
  let n = 0;
  const calls = [];
  globalThis.fetch = async (url, options) => {
    calls.push({ url, ...options });
    return new Response(JSON.stringify({ number: 42, secret: "x" }), { status: github });
  };
  const env = {
    REPO: "o/r", GITHUB_TOKEN: "T", DAILY_CAP: cap, LIMITER: limiter,
    DB: { prepare: () => ({ bind: () => ({ first: async () => ({ n: ++n }) }) }) },
  };
  const post = (body, path = "/report", method = "POST") => worker.fetch(new Request("https://w.test" + path, {
    method, body: method === "POST" ? (typeof body === "string" ? body : JSON.stringify(body)) : undefined,
  }), env);
  return { calls, post };
}

test("a report becomes an issue, and only its number comes back", async () => {
  const { calls, post } = setup();
  const res = await post({ text: "It breaks", info: "app: 0.64.0", contact: "", song: "" });
  assert.equal(res.status, 201);
  assert.deepEqual(await res.json(), { number: 42 });
  assert.equal(calls[0].url, "https://api.github.com/repos/o/r/issues");
  assert.equal(calls[0].headers.Authorization, "Bearer T");
  assert.match(JSON.parse(calls[0].body).body, /app: 0\.64\.0/);
});

test("what is not a report never reaches GitHub", async () => {
  const { calls, post } = setup();
  for (const bad of ["no json", "[]", "null", {}, { text: "  " }, { text: 5 }, { text: "x".repeat(4001) }])
    assert.equal((await post(bad)).status, 400);
  assert.equal((await post("x".repeat(100_001))).status, 413);
  assert.equal((await post({ text: "x" }, "/other")).status, 404);
  assert.equal((await post(null, "/report", "GET")).status, 405);
  assert.equal(calls.length, 0);
});

test("daily cap, burst limiter and GitHub errors", async () => {
  const capped = setup({ cap: "2" });
  const codes = [];
  for (let i = 0; i < 3; i++) codes.push((await capped.post({ text: "x" })).status);
  assert.deepEqual(codes, [201, 201, 429]);
  assert.equal(capped.calls.length, 2);
  const busy = setup({ limiter: { limit: async () => ({ success: false }) } });
  assert.equal((await busy.post({ text: "x" })).status, 429);
  const down = await setup({ github: 401 }).post({ text: "x" });
  assert.equal(down.status, 502);
  assert.deepEqual(await down.json(), { error: "not stored" });
});

test("the sender's text stays text", () => {
  assert.equal(fence("a ``` b").split("\n")[0], "````text");
  const made = issue(check({ text: "@mario see #1 <b>\nsecond" }));
  assert.equal(made.title, "[app] mario see 1 b");
  assert.ok(issue(check({ text: "x", song: "y".repeat(40000), info: "i".repeat(8000) })).body.length < 65536);
});
