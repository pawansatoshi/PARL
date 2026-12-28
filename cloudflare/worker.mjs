// Public signal only. Never accept a client-selected task, repository or URL.
export const deadline = Date.parse("2027-01-28T23:59:00Z");
const day = ms => new Date(ms).toISOString().slice(0,10);
const headers = {"Cache-Control":"no-store"};
export default {
  async scheduled(event, env) {
    if (event.scheduledTime >= deadline || Date.now() >= deadline) return;
    await env.JOBS.send({day:day(event.scheduledTime)});
  },
  async queue(batch, env) {
    const today = day(Date.now());
    if (Date.now() >= deadline || !batch.messages.some(m => m.body?.day === today)) return;
    await env.DB.prepare("CREATE TABLE IF NOT EXISTS slots(day TEXT PRIMARY KEY)").run();
    await env.DB.prepare("INSERT OR IGNORE INTO slots(day) VALUES (?)").bind(today).run();
  },
  async fetch(request, env) {
    const now = Date.now(), url = new URL(request.url);
    if (request.method !== "GET" || !["/", "/ready"].includes(url.pathname) || url.search)
      return new Response(null,{status:404, headers});
    const today = day(now);
    // A D1 outage or an uninitialized DB cannot authorize work.
    let ready = false;
    if (now < deadline) {
      try {
        ready = !!await env.DB.prepare("SELECT day FROM slots WHERE day=?").bind(today).first();
      } catch {
        return new Response("Unavailable",{status:503,headers});
      }
    }
    if (url.pathname === "/ready")
      return Response.json({day:today,ready},{headers});
    return new Response("PARL V16 · "+today+" UTC\nDaily signal "+(ready?"ready":"closed")+
      "\nExecution and verification are tracked separately in GitHub Actions.\n",
      {headers:{...headers,"Content-Type":"text/plain; charset=utf-8"}});
  }
};
