// The service behind "Report a problem" (SPEC §8.2c): checks a report, counts it against a daily cap and opens an issue
// in a private GitHub repository. The GitHub token is a secret of this Worker: never here, never in the app.
// No IP address or other data of the sender is read or stored, apart from what the report says.
// Settings (wrangler.toml): REPO "owner/name", DAILY_CAP. Secret: GITHUB_TOKEN. Bindings: DB (D1, schema.sql), LIMITER.

const MAX_BODY = 100_000;                       // characters
const LIMITS = { text: 4000, contact: 200, info: 8000, song: 40000 };

const answer = (status, body) => new Response(JSON.stringify(body), {
  status, headers: { "Content-Type": "application/json", "Cache-Control": "no-store" },
});

// The fields of a valid report, or null.
export function check(data) {
  if (!data || typeof data !== "object" || Array.isArray(data)) return null;
  const out = {};
  for (const [name, max] of Object.entries(LIMITS)) {
    const value = data[name] ?? "";
    if (typeof value !== "string" || value.length > max) return null;
    out[name] = value.trim();
  }
  return out.text ? out : null;
}

// Whatever the sender wrote stays text: inside a fence longer than any run of backticks in it.
export function fence(text) {
  const longest = Math.max(0, ...(text.match(/`+/g) ?? []).map((x) => x.length));
  const marks = "`".repeat(Math.max(3, longest + 1));
  return `${marks}text\n${text}\n${marks}`;
}

export function issue(report) {
  // no @mentions, #references or markup from a title written by a stranger
  const line = report.text.split(/\r?\n/)[0].replace(/[@#<>`[\]]/g, " ").replace(/\s+/g, " ").trim();
  const parts = [fence(report.text)];
  if (report.contact) parts.push("**Contact**", fence(report.contact));
  if (report.info) parts.push("**Data**", fence(report.info));
  if (report.song) parts.push("**Song**", fence(report.song));
  return { title: `[app] ${line.slice(0, 90) || "Report"}`, body: parts.join("\n\n") };
}

// One more report today: false if the cap is reached.
async function counted(env) {
  const day = new Date().toISOString().slice(0, 10);
  const row = await env.DB.prepare(
    "INSERT INTO reports (day, n) VALUES (?1, 1) ON CONFLICT (day) DO UPDATE SET n = n + 1 RETURNING n",
  ).bind(day).first();
  return row.n <= Number(env.DAILY_CAP || 100);
}

export default {
  async fetch(request, env) {
    if (new URL(request.url).pathname !== "/report") return answer(404, { error: "not found" });
    if (request.method !== "POST") return answer(405, { error: "POST only" });
    if (Number(request.headers.get("Content-Length") ?? 0) > MAX_BODY * 4) return answer(413, { error: "too large" });
    let report;
    try {
      const raw = await request.text();
      if (raw.length > MAX_BODY) return answer(413, { error: "too large" });
      report = check(JSON.parse(raw));
    } catch {
      report = null;
    }
    if (!report) return answer(400, { error: "not a report" });
    try {
      // a first brake on bursts, one key for everybody (addresses are not used)
      if (env.LIMITER && !(await env.LIMITER.limit({ key: "report" })).success) return answer(429, { error: "busy" });
      if (!(await counted(env))) return answer(429, { error: "daily limit" });
      const sent = await fetch(`https://api.github.com/repos/${env.REPO}/issues`, {
        method: "POST",
        headers: {
          Authorization: `Bearer ${env.GITHUB_TOKEN}`, Accept: "application/vnd.github+json",
          "Content-Type": "application/json", "User-Agent": "modernsheet-reports",
        },
        body: JSON.stringify(issue(report)),
      });
      if (!sent.ok) {
        console.error("GitHub answered", sent.status);          // the status only: never the report
        return answer(502, { error: "not stored" });
      }
      return answer(201, { number: (await sent.json()).number });
    } catch (err) {
      console.error("failed:", err?.name);
      return answer(502, { error: "not stored" });
    }
  },
};
