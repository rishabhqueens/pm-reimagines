// Seeds richer mock data into the TAM mockapi project, throttled to respect the free-tier limit.
// Resumable + idempotent-ish: each endpoint has a target count; only the shortfall is added.
const BASE = "https://6a209182e96c1d13b5879ebf.mockapi.io";

const BRANCHES = ["Sales", "HR", "Engineering", "Operations", "Finance"];
const FIRST = ["liam","noah","emma","olivia","ava","sophia","mia","ethan","james","ben","zoe","ruby","kai","leo","nora","ivy","omar","sara","raj","mei","jon","tara","cole","dana","priya","marco","leah","tom","rachel","sam"];
const LAST = ["park","reed","shah","cruz","vance","obrien","kim","lopez","singh","novak","frost","mehta","duval","okoye","romano","klein","abe","diaz","wolfe","grant"];
const COURSES = [["c01","Sales Fundamentals"],["c02","Compliance 101"],["c03","Product Deep Dive"],["c04","Leadership Essentials"],["c05","Data Privacy & GDPR"],["c06","Onboarding Basics"],["c07","Advanced Prospecting"],["c08","Customer Success 201"]];
const ENDPOINTS = ["/learn/v1/enrollments","/learn/v1/users","/learn/v1/courses","/learn/v1/reports","/learn/v1/sessions"];

const rand = (a) => a[Math.floor(Math.random() * a.length)];
const ri = (min, max) => Math.floor(Math.random() * (max - min + 1)) + min;
const dateNDaysAgo = (n) => { const d = new Date(); d.setDate(d.getDate() - n); return d.toISOString().slice(0, 10); };
const sleep = (ms) => new Promise(r => setTimeout(r, ms));

async function req(path, opts, tries = 6) {
  for (let i = 0; i < tries; i++) {
    const r = await fetch(`${BASE}/${path}`, opts);
    if (r.status === 429) { await sleep(2000 * (i + 1)); continue; }
    if (!r.ok) throw new Error(`${path} ${opts?.method || "GET"} ${r.status}`);
    return r.json();
  }
  throw new Error(`${path}: rate-limited after ${tries} tries`);
}
const getCount = async (ep) => (await req(ep)).length;
async function post(ep, body) { await req(ep, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }); await sleep(700); }

function newUser() {
  const fn = rand(FIRST), ln = rand(LAST);
  const days = Math.random() < 0.55 ? ri(0, 30) : ri(31, 200);
  const status = days <= 60 ? (Math.random() < 0.85 ? "active" : "inactive") : (Math.random() < 0.4 ? "active" : "inactive");
  return { username: `${fn}.${ln}${ri(1,99)}`, email: `${fn}.${ln}@acmecorp.com`, branch: rand(BRANCHES), status, last_login: dateNDaysAgo(days), days_since_login: days, created_at: dateNDaysAgo(ri(120,600)) };
}
function newEnrollment() {
  const c = rand(COURSES); const roll = Math.random();
  const status = roll < 0.45 ? "completed" : roll < 0.75 ? "in_progress" : "not_started";
  return { user_id: `u${ri(1,80)}`, course_id: c[0], course_name: c[1], status, completion_date: status === "completed" ? dateNDaysAgo(ri(1,90)) : null, score: status === "completed" ? ri(60,100) : null, enrolled_at: dateNDaysAgo(ri(30,200)) };
}
function newLog() {
  const err = Math.random() < 0.2;
  return { timestamp: new Date(Date.now() - ri(0,30)*86400000).toISOString(), endpoint: rand(ENDPOINTS), method: rand(["GET","POST","PUT"]), status_code: err ? rand([400,401,429,500,503]) : 200, response_ms: err ? ri(800,4000) : ri(80,600), error: err };
}

async function topUp(ep, target, factory) {
  const have = await getCount(ep);
  const need = Math.max(0, target - have);
  console.log(`${ep}: have ${have}, target ${target} -> adding ${need}`);
  for (let i = 0; i < need; i++) { await post(ep, factory()); if ((i+1) % 10 === 0) console.log(`  ${ep}: +${i+1}`); }
}

(async () => {
  await topUp("users", 80, newUser);
  await topUp("enrollments", 80, newEnrollment);
  await topUp("api-logs", 40, newLog);
  console.log("Final:", "users", await getCount("users"), "enrollments", await getCount("enrollments"), "api-logs", await getCount("api-logs"));
})();
