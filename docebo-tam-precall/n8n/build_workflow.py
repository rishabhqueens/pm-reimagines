#!/usr/bin/env python3
"""Build the webhook-triggered TAM Pre-Call workflow JSON."""
import json

OPENAI_KEY = "YOUR_OPENAI_API_KEY"

# ---- JS code blocks (raw strings: real newlines stay real; \n stays as backslash-n) ----

PARSE = r"""const root = $input.first().json;
const body = (root && root.body) ? root.body : root;

const METRIC_KEY_MAP = {
  'Training completion rate': 'training_completion_pct',
  'Seat utilisation': 'seat_utilisation_pct',
  'Monthly active users': 'monthly_active_users_pct',
  'Course enrolment rate': 'course_enrolment_pct',
  'Login frequency': 'login_frequency_pct',
  'API error rate': 'api_error_rate_pct',
  'Support ticket volume': 'support_ticket_volume_pct',
  'Onboarding completion': 'onboarding_completion_pct',
  'Certification rate': 'certification_rate_pct',
  'Time-to-first-login': 'time_to_first_login_pct'
};

// The webpage sends business_objectives as a structured array.
let objectives = [];
if (Array.isArray(body.business_objectives)) {
  objectives = body.business_objectives
    .filter(o => o && o.metric && o.metric !== 'None')
    .map(o => {
      const direction = o.direction || 'increase';
      const key = o.key || METRIC_KEY_MAP[o.metric] || (o.metric.toLowerCase().replace(/[^a-z0-9]+/g, '_') + '_pct');
      return {
        metric: o.metric,
        key,
        target_pct: parseFloat(o.target_pct != null ? o.target_pct : o.target) || 50,
        direction,
        query_operator: o.query_operator || (direction === 'increase' ? '>=' : '<=')
      };
    });
}

const thr = body.alert_thresholds || {};

return [{ json: {
  client: {
    name: body.client_name || 'Acme Corp',
    docebo_subdomain: body.docebo_subdomain || 'mock',
    api_key: body.api_key || 'mock-key',
    support_api_key: body.support_api_key || 'mock-key'
  },
  lookback_days: parseInt(body.lookback_days) || 90,
  business_objectives: objectives,
  alert_thresholds: {
    seat_utilisation_red_below: parseFloat(thr.seat_utilisation_red_below) || 60,
    completion_rate_red_below: parseFloat(thr.completion_rate_red_below) || 50,
    api_error_rate_red_above: parseFloat(thr.api_error_rate_red_above) || 5
  },
  report_email: (body.report_email || '').toString().trim(),
  tam_name: (body.tam_name || '').toString().trim(),
  workflow_meta: {
    triggered_at: new Date().toISOString(),
    branches: ['activity_metrics', 'red_alerts', 'support_analysis', 'positive_wins']
  }
}}];"""

B1 = r"""const payload = $('Parse & Structure Payload').first().json;
const lookback = payload.lookback_days || 90;

async function fetchJson(url) {
  try {
    const r = await this.helpers.httpRequest({ method: 'GET', url, json: true });
    return Array.isArray(r) ? r : [];
  } catch (e) { return []; }
}

const users = await fetchJson.call(this, 'https://6a209182e96c1d13b5879ebf.mockapi.io/users');
const enrollments = await fetchJson.call(this, 'https://6a209182e96c1d13b5879ebf.mockapi.io/enrollments');
const apiLogs = await fetchJson.call(this, 'https://6a209182e96c1d13b5879ebf.mockapi.io/api-logs');
const tickets = await fetchJson.call(this, 'https://6a209182e96c1d13b5879ebf.mockapi.io/tickets');

const pct = (n, d) => Math.round((n / (d || 1)) * 100);

// ---- users ----
const totalUsers = users.length || 1;
const activeUsers = users.filter(u => u.status === 'active').length;
const mau = users.filter(u => (u.days_since_login != null ? u.days_since_login : 999) <= 30).length;
const loggedInWindow = users.filter(u => (u.days_since_login != null ? u.days_since_login : 999) <= lookback).length;
const everLoggedIn = users.filter(u => !!u.last_login).length;
const fastFirstLogin = users.filter(u => u.status === 'active' && (u.days_since_login != null ? u.days_since_login : 999) <= 14).length;
const inactiveLong = users.filter(u => (u.days_since_login != null ? u.days_since_login : 0) > 60).length;

// ---- enrollments ----
const totalEnrollments = enrollments.length || 1;
const completed = enrollments.filter(e => e.status === 'completed').length;
const inProgress = enrollments.filter(e => e.status === 'in_progress').length;
const notStarted = enrollments.filter(e => e.status === 'not_started').length;

// ---- api logs ----
const totalApiCalls = apiLogs.length || 1;
const errorCalls = apiLogs.filter(l => l.error === true).length;
const avgResponseMs = Math.round(apiLogs.reduce((s, l) => s + (l.response_ms || 0), 0) / totalApiCalls);

// ---- tickets ----
const totalTickets = tickets.length || 1;
const openTickets = tickets.filter(t => {
  const st = (t.status || '').toLowerCase();
  return st !== 'closed' && st !== 'resolved';
}).length;

// ---- all 10 selectable metrics ----
const metrics = {
  seat_utilisation_pct: pct(activeUsers, totalUsers),
  training_completion_pct: pct(completed, totalEnrollments),
  monthly_active_users_pct: pct(mau, totalUsers),
  course_enrolment_pct: pct(inProgress + completed, totalEnrollments),
  login_frequency_pct: pct(loggedInWindow, totalUsers),
  api_error_rate_pct: pct(errorCalls, totalApiCalls),
  support_ticket_volume_pct: pct(openTickets, totalTickets),
  onboarding_completion_pct: pct(everLoggedIn, totalUsers),
  certification_rate_pct: pct(completed, totalEnrollments),
  time_to_first_login_pct: pct(fastFirstLogin, totalUsers)
};

// ---- per-branch drill-down (for the Probe panel) ----
const branchMap = {};
for (const u of users) {
  const b = u.branch || 'Unknown';
  if (!branchMap[b]) branchMap[b] = { total: 0, active: 0 };
  branchMap[b].total++;
  if (u.status === 'active') branchMap[b].active++;
}
const perBranch = Object.keys(branchMap).map(b => ({
  branch: b,
  total: branchMap[b].total,
  active: branchMap[b].active,
  utilisation_pct: pct(branchMap[b].active, branchMap[b].total)
})).sort((a, b) => b.total - a.total);

// ---- provenance: exact formula with real component numbers ----
const provenance = {
  seat_utilisation_pct: `${activeUsers} active users ÷ ${totalUsers} licensed seats = ${metrics.seat_utilisation_pct}%`,
  training_completion_pct: `${completed} completed ÷ ${totalEnrollments} enrollments = ${metrics.training_completion_pct}%`,
  monthly_active_users_pct: `${mau} users logged in ≤30d ÷ ${totalUsers} users = ${metrics.monthly_active_users_pct}%`,
  course_enrolment_pct: `${inProgress + completed} started (in-progress + completed) ÷ ${totalEnrollments} enrollments = ${metrics.course_enrolment_pct}%`,
  login_frequency_pct: `${loggedInWindow} users active in last ${lookback}d ÷ ${totalUsers} users = ${metrics.login_frequency_pct}%`,
  api_error_rate_pct: `${errorCalls} errored calls ÷ ${totalApiCalls} API calls = ${metrics.api_error_rate_pct}%`,
  support_ticket_volume_pct: `${openTickets} open ÷ ${totalTickets} tickets = ${metrics.support_ticket_volume_pct}%`,
  onboarding_completion_pct: `${everLoggedIn} users that ever logged in ÷ ${totalUsers} users = ${metrics.onboarding_completion_pct}% (proxy)`,
  certification_rate_pct: `${completed} completed enrollments ÷ ${totalEnrollments} = ${metrics.certification_rate_pct}% (proxy for certified)`,
  time_to_first_login_pct: `${fastFirstLogin} active users logged in ≤14d ÷ ${totalUsers} = ${metrics.time_to_first_login_pct}% (proxy)`
};

return [{ json: {
  section: 'activity_metrics',
  total_licensed_seats: totalUsers,
  active_users: activeUsers,
  total_enrollments: totalEnrollments,
  completed_enrollments: completed,
  in_progress_enrollments: inProgress,
  not_started_enrollments: notStarted,
  total_api_calls: totalApiCalls,
  api_error_calls: errorCalls,
  avg_api_response_ms: avgResponseMs,
  total_tickets: totalTickets,
  open_tickets: openTickets,
  users_inactive_60_plus_days: inactiveLong,
  lookback_days: lookback,
  ...metrics,
  per_branch: perBranch,
  provenance
}}];"""

B2 = r"""const metrics = $('B1: Fetch & Compute Metrics').first().json;
const payload = $('Parse & Structure Payload').first().json;
const t = payload.alert_thresholds;
const objectives = payload.business_objectives;

const flags = [];

if (metrics.seat_utilisation_pct < t.seat_utilisation_red_below) {
  flags.push({
    flag: 'Low seat utilisation',
    severity: metrics.seat_utilisation_pct < 40 ? 3 : 2,
    value: metrics.seat_utilisation_pct + '%',
    threshold: t.seat_utilisation_red_below + '%',
    detail: `Only ${metrics.active_users} of ${metrics.total_licensed_seats} licensed seats are active. ${metrics.users_inactive_60_plus_days} users haven't logged in for 60+ days.`
  });
}

if (metrics.training_completion_pct < t.completion_rate_red_below) {
  flags.push({
    flag: 'Low training completion rate',
    severity: metrics.training_completion_pct < 30 ? 3 : 2,
    value: metrics.training_completion_pct + '%',
    threshold: t.completion_rate_red_below + '%',
    detail: `${metrics.not_started_enrollments} enrollments not started, ${metrics.in_progress_enrollments} in progress.`
  });
}

if (metrics.api_error_rate_pct > t.api_error_rate_red_above) {
  flags.push({
    flag: 'Elevated API error rate',
    severity: metrics.api_error_rate_pct > 15 ? 3 : 2,
    value: metrics.api_error_rate_pct + '%',
    threshold: t.api_error_rate_red_above + '%',
    detail: `${metrics.api_error_calls} errors in ${metrics.total_api_calls} API calls. Avg response time: ${metrics.avg_api_response_ms}ms.`
  });
}

for (const obj of objectives) {
  const actual = metrics[obj.key];
  if (actual === undefined) continue;
  const missed = obj.direction === 'increase' ? actual < obj.target_pct : actual > obj.target_pct;
  if (missed) {
    flags.push({
      flag: `Business goal off-track: ${obj.metric}`,
      severity: 2,
      value: actual + '%',
      threshold: obj.target_pct + '% (' + obj.direction + ')',
      detail: `Client set a goal to ${obj.direction} ${obj.metric} to ${obj.target_pct}%. Current: ${actual}%.`
    });
  }
}

const maxSeverity = flags.length > 0 ? Math.max(...flags.map(f => f.severity)) : 0;
const overallRisk = maxSeverity === 3 ? 'critical' : maxSeverity === 2 ? 'at-risk' : 'healthy';

return [{ json: {
  section: 'red_alerts',
  overall_risk: overallRisk,
  alert_count: flags.length,
  flags
}}];"""

B3_PREP = r"""const tickets = $input.all().map(i => i.json);
const latest50 = tickets.slice(0, 50);
const summary = latest50.map(t =>
  `[${t.priority.toUpperCase()}] ${t.subject} (${t.category}, ${t.status}): ${t.description.substring(0, 120)}...`
).join('\n');

return [{ json: { tickets_text: summary, ticket_count: latest50.length, raw_tickets: latest50 } }];"""

B3_CLAUDE = r"""const ticketsText = $('B3: Prepare Ticket Text').first().json.tickets_text;

const response = await this.helpers.httpRequest({
  method: 'POST',
  url: 'https://api.openai.com/v1/chat/completions',
  headers: {
    'Authorization': 'Bearer __OPENAI_KEY__',
    'Content-Type': 'application/json'
  },
  body: {
    model: 'gpt-4o',
    max_tokens: 1000,
    messages: [{
      role: 'user',
      content: 'Analyze these support tickets and return ONLY a JSON object (no markdown) with keys: sentiment_score (integer 1-10), sentiment_label (string), top_issue_categories (array of 3 strings), recurring_themes (array of strings), urgent_escalation_risks (array of strings), tam_recommendation (string), positive_signals (array of strings).\n\nTickets:\n' + ticketsText
    }]
  },
  json: true
});

const text = response.choices[0].message.content;
let parsed;
try {
  parsed = JSON.parse(text.replace(/```json|```/g, '').trim());
} catch(e) {
  parsed = { error: 'Parse failed', raw: text };
}
return [{ json: { section: 'support_analysis', ...parsed } }];""".replace("__OPENAI_KEY__", OPENAI_KEY)

B4 = r"""const metrics = $('B1: Fetch & Compute Metrics').first().json;
const payload = $('Parse & Structure Payload').first().json;
const objectives = payload.business_objectives;

const wins = [];
const congrats = [];

for (const obj of objectives) {
  const actual = metrics[obj.key];
  if (actual === undefined) continue;
  const achieved = obj.direction === 'increase' ? actual >= obj.target_pct : actual <= obj.target_pct;
  if (achieved) {
    wins.push({
      metric: obj.metric,
      target: obj.target_pct + '%',
      actual: actual + '%',
      direction: obj.direction,
      exceeded_by: obj.direction === 'increase'
        ? (actual - obj.target_pct) + '%'
        : (obj.target_pct - actual) + '%'
    });
    congrats.push(
      `Your ${obj.metric} has reached ${actual}% — exceeding your ${obj.target_pct}% target. This is a strong indicator that your learning program is delivering real business impact.`
    );
  }
}

const hasWins = wins.length > 0;

return [{ json: {
  section: 'positive_wins',
  has_wins: hasWins,
  win_count: wins.length,
  wins,
  congratulations_talking_points: congrats
}}];"""

MERGE = r"""const payload = $('Parse & Structure Payload').first().json;

let metrics = {};
let alerts = {};
let support = {};
let wins = {};

try { metrics = $('B1: Fetch & Compute Metrics').first().json; } catch(e) {}
try { alerts  = $('B2: Compute Red Alerts').first().json; } catch(e) {}
try { support = $('B3: Claude — Analyze Tickets').first().json; } catch(e) {}
try { wins    = $('B4: Compute Positive Wins').first().json; } catch(e) {}

return [{ json: {
  client: payload.client.name,
  tam_name: payload.tam_name || '',
  lookback_days: payload.lookback_days,
  business_objectives: payload.business_objectives,
  alert_thresholds: payload.alert_thresholds,
  report_email: payload.report_email,
  triggered_at: payload.workflow_meta.triggered_at,
  activity_metrics: metrics,
  red_alerts: alerts,
  support_analysis: support,
  positive_wins: wins
}}];"""

SCORECARD = r"""const merged = $input.first().json;
const m = merged.activity_metrics || {};
const objectives = merged.business_objectives || [];
const prov = m.provenance || {};

// Two benchmark references per metric (sample numbers):
// (1) average across this TAM's assigned accounts, (2) overall company average.
const BENCHMARKS = {
  seat_utilisation_pct:      { assigned_accounts_avg: 68, company_avg: 72 },
  training_completion_pct:   { assigned_accounts_avg: 58, company_avg: 63 },
  monthly_active_users_pct:  { assigned_accounts_avg: 64, company_avg: 70 },
  course_enrolment_pct:      { assigned_accounts_avg: 71, company_avg: 75 },
  login_frequency_pct:       { assigned_accounts_avg: 60, company_avg: 66 },
  api_error_rate_pct:        { assigned_accounts_avg: 4,  company_avg: 3 },
  support_ticket_volume_pct: { assigned_accounts_avg: 22, company_avg: 18 },
  onboarding_completion_pct: { assigned_accounts_avg: 80, company_avg: 85 },
  certification_rate_pct:    { assigned_accounts_avg: 52, company_avg: 57 },
  time_to_first_login_pct:   { assigned_accounts_avg: 45, company_avg: 50 }
};

const scorecard = objectives.map(o => {
  const actual = m[o.key];
  const hasActual = actual !== undefined && actual !== null;
  const bm = BENCHMARKS[o.key] || { assigned_accounts_avg: null, company_avg: null };
  const onTrack = !hasActual ? null : (o.direction === 'increase' ? actual >= o.target_pct : actual <= o.target_pct);
  const gap = hasActual ? Math.round((o.direction === 'increase' ? (actual - o.target_pct) : (o.target_pct - actual)) * 10) / 10 : null;
  const delta = (ref) => (hasActual && ref != null) ? Math.round((actual - ref) * 10) / 10 : null;
  return {
    metric: o.metric,
    key: o.key,
    actual: hasActual ? actual : null,
    target: o.target_pct,
    direction: o.direction,
    status: onTrack === null ? 'no data' : (onTrack ? 'on track' : 'off track'),
    gap,
    provenance: prov[o.key] || 'Derived from Docebo activity data for this account.',
    benchmark_assigned: bm.assigned_accounts_avg,
    benchmark_company: bm.company_avg,
    vs_assigned: delta(bm.assigned_accounts_avg),
    vs_company: delta(bm.company_avg)
  };
});

// ---- Engagement radar: account actual vs benchmarks across fixed engagement axes ----
const RADAR_AXES = [
  { key: 'seat_utilisation_pct',     label: 'Seat utilisation' },
  { key: 'training_completion_pct',  label: 'Completion' },
  { key: 'monthly_active_users_pct', label: 'Monthly active' },
  { key: 'course_enrolment_pct',     label: 'Enrolment' },
  { key: 'login_frequency_pct',      label: 'Login frequency' },
  { key: 'certification_rate_pct',   label: 'Certification' }
];
const engagement_radar = RADAR_AXES.map(ax => ({
  key: ax.key,
  label: ax.label,
  actual: m[ax.key] != null ? m[ax.key] : 0,
  assigned_avg: (BENCHMARKS[ax.key] || {}).assigned_accounts_avg != null ? BENCHMARKS[ax.key].assigned_accounts_avg : 0,
  company_avg: (BENCHMARKS[ax.key] || {}).company_avg != null ? BENCHMARKS[ax.key].company_avg : 0
}));

// ---- Account details (fabricated sample metadata per account) ----
const ACCOUNTS_META = {
  'Acme Corp':            { account_rep: 'Dana Whitfield', plan: 'Enterprise',  billing_mrr: '$18,500', contract_start: '2024-02-01', contract_end: '2026-01-31', region: 'North America' },
  'Globex Corporation':   { account_rep: 'Tom Halloran',   plan: 'Enterprise',  billing_mrr: '$24,200', contract_start: '2023-11-15', contract_end: '2025-11-14', region: 'EMEA' },
  'Initech':              { account_rep: 'Rachel Okoye',    plan: 'Growth',      billing_mrr: '$9,800',  contract_start: '2024-06-01', contract_end: '2026-05-31', region: 'North America' },
  'Umbrella Inc':         { account_rep: 'Marco Bianchi',   plan: 'Enterprise',  billing_mrr: '$31,000', contract_start: '2023-04-01', contract_end: '2026-03-31', region: 'APAC' },
  'Soylent Industries':   { account_rep: 'Priya Raman',     plan: 'Growth',      billing_mrr: '$12,400', contract_start: '2024-09-01', contract_end: '2025-08-31', region: 'North America' },
  'Stark Industries':     { account_rep: 'Leah Kowalski',   plan: 'Enterprise+', billing_mrr: '$44,750', contract_start: '2022-12-01', contract_end: '2025-11-30', region: 'EMEA' }
};
const meta = ACCOUNTS_META[merged.client] || { account_rep: 'Unassigned', plan: 'Standard', billing_mrr: '—', contract_start: '—', contract_end: '—', region: '—' };
const account_details = {
  account_name: merged.client,
  tam: merged.tam_name || '—',
  account_rep: meta.account_rep,
  status: 'Active',
  plan: meta.plan,
  region: meta.region,
  seats: m.total_licensed_seats != null ? m.total_licensed_seats : null,
  active_users: m.active_users != null ? m.active_users : null,
  billing_mrr: meta.billing_mrr,
  contract_start: meta.contract_start,
  contract_end: meta.contract_end
};

return [{ json: { ...merged, objectives_scorecard: scorecard, per_branch: m.per_branch || [], engagement_radar, account_details } }];"""

BRIEFING = r"""const d = $input.first().json;
const sc = d.objectives_scorecard || [];

const scText = sc.map(o =>
  `- ${o.metric} [key=${o.key}]: actual ${o.actual != null ? o.actual : 'N/A'}%, target ${o.target}% (${o.direction}) -> ${o.status}. Benchmarks: your-accounts ${o.benchmark_assigned}%, company ${o.benchmark_company}%. Provenance: ${o.provenance}`
).join('\n');

const prompt = `You are a Senior Technical Account Manager at Docebo preparing for a client call with ${d.client}.\nUse ONLY the data provided below. Be specific and tie everything to the selected objectives.\nReturn ONLY a JSON object (no markdown), with EXACTLY this shape:\n{\n "account_health": "CRITICAL | AT-RISK | HEALTHY",\n "headline": "one sentence overall status",\n "executive_summary": "3-4 sentences tying directly to the selected objectives",\n "objectives": [ { "key": "<metric key>", "talking_point": "actual vs target framed for the client", "probe_questions": ["1-2 sharp questions to dig into the data on the call"], "benchmark_commentary": "how the actual compares to the assigned-accounts and company benchmarks" } ],\n "call_agenda": ["item 1","item 2","item 3"],\n "risks_summary": "tie to red flags + support",\n "wins_summary": "what to celebrate"\n}\nInclude one objectives[] entry for EVERY selected objective, keyed by its exact key.\n\nSELECTED OBJECTIVES + DATA:\n${scText}\n\nOVERALL RISK: ${d.red_alerts?.overall_risk ?? 'healthy'} (${d.red_alerts?.alert_count ?? 0} alerts)\nRED FLAGS: ${JSON.stringify(d.red_alerts?.flags ?? [])}\nSUPPORT: sentiment ${d.support_analysis?.sentiment_score ?? 'N/A'}/10 (${d.support_analysis?.sentiment_label ?? ''}); top issues ${JSON.stringify(d.support_analysis?.top_issue_categories ?? [])}; recommendation: ${d.support_analysis?.tam_recommendation ?? 'N/A'}\nWINS: ${JSON.stringify(d.positive_wins?.wins ?? [])}\nPER-BRANCH USAGE: ${JSON.stringify(d.per_branch ?? [])}`;

const response = await this.helpers.httpRequest({
  method: 'POST',
  url: 'https://api.openai.com/v1/chat/completions',
  headers: {
    'Authorization': 'Bearer __OPENAI_KEY__',
    'Content-Type': 'application/json'
  },
  body: {
    model: 'gpt-4o',
    max_tokens: 1800,
    messages: [{ role: 'user', content: prompt }]
  },
  json: true
});

let synthesis;
const text = response.choices[0].message.content;
try {
  synthesis = JSON.parse(text.replace(/```json|```/g, '').trim());
} catch (e) {
  synthesis = {
    account_health: (d.red_alerts?.overall_risk || 'healthy').toUpperCase(),
    headline: '',
    executive_summary: text,
    objectives: [],
    call_agenda: [],
    risks_summary: '',
    wins_summary: ''
  };
}

const briefText = [
  synthesis.headline,
  '',
  synthesis.executive_summary,
  '',
  'Call agenda:',
  ...(synthesis.call_agenda || []).map((x, i) => `${i + 1}. ${x}`)
].filter(x => x !== undefined).join('\n');

return [{ json: { ...d, synthesis, tam_briefing: briefText } }];""".replace("__OPENAI_KEY__", OPENAI_KEY)

ATTACH = r"""const d = $input.first().json;
return [{ json: d }];"""

BUILD_CSV = r"""const d = $input.first().json;
const m = d.activity_metrics;
const a = d.red_alerts;
const s = d.support_analysis;
const w = d.positive_wins;

const rows = [
  ['TAM Pre-Call Report', '', '', '', '', '', '', ''],
  ['Client', d.client, 'Run date', d.triggered_at.split('T')[0], 'Lookback', d.lookback_days + ' days', '', ''],
  ['', '', '', '', '', '', '', ''],
  ['ACTIVITY METRICS', '', '', '', '', '', '', ''],
  ['Metric', 'Value', 'Threshold', 'Status', '', '', '', ''],
  ['Seat utilisation', m.seat_utilisation_pct + '%', d.alert_thresholds.seat_utilisation_red_below + '%', m.seat_utilisation_pct < d.alert_thresholds.seat_utilisation_red_below ? 'AT RISK' : 'OK', '', '', '', ''],
  ['Training completion', m.training_completion_pct + '%', d.alert_thresholds.completion_rate_red_below + '%', m.training_completion_pct < d.alert_thresholds.completion_rate_red_below ? 'AT RISK' : 'OK', '', '', '', ''],
  ['API error rate', m.api_error_rate_pct + '%', d.alert_thresholds.api_error_rate_red_above + '%', m.api_error_rate_pct > d.alert_thresholds.api_error_rate_red_above ? 'AT RISK' : 'OK', '', '', '', ''],
  ['Active users', m.active_users, 'of', m.total_licensed_seats, 'licensed', '', '', ''],
  ['Avg API response', m.avg_api_response_ms + 'ms', '', '', '', '', '', ''],
  ['', '', '', '', '', '', '', ''],
  ['RED ALERTS', '', '', '', '', '', '', ''],
  ['Overall risk', a.overall_risk.toUpperCase(), 'Alert count', a.alert_count, '', '', '', ''],
  ...( a.flags || []).map(f => ['  FLAG', f.flag, 'Severity', f.severity, 'Value', f.value, 'vs', f.threshold]),
  ['', '', '', '', '', '', '', ''],
  ['SUPPORT ANALYSIS', '', '', '', '', '', '', ''],
  ['Sentiment score', s.sentiment_score + '/10', 'Label', s.sentiment_label, '', '', '', ''],
  ['Top issues', (s.top_issue_categories || []).join(' | '), '', '', '', '', '', ''],
  ['TAM recommendation', s.tam_recommendation || '', '', '', '', '', '', ''],
  ['', '', '', '', '', '', '', ''],
  ['POSITIVE WINS', '', '', '', '', '', '', ''],
  ['Wins count', w.win_count, '', '', '', '', '', ''],
  ...(w.wins || []).map(win => ['  WIN', win.metric, 'Target', win.target, 'Actual', win.actual, 'Exceeded by', win.exceeded_by]),
  ['', '', '', '', '', '', '', ''],
  ['BUSINESS OBJECTIVES', '', '', '', '', '', '', ''],
  ['Metric', 'Key', 'Target %', 'Direction', 'Operator', '', '', ''],
  ...(d.business_objectives || []).map(o => [o.metric, o.key, o.target_pct + '%', o.direction, o.query_operator, '', '', ''])
];

return rows.map(row => ({ json: { row } }));"""

BUILD_EMAIL = r"""const d = $input.first().json;
const a = d.red_alerts || {};
const s = d.support_analysis || {};
const w = d.positive_wins || {};
const sc = d.objectives_scorecard || [];
const syn = d.synthesis || {};
const synByKey = {};
(syn.objectives || []).forEach(o => { synByKey[o.key] = o; });

const esc = (x) => String(x == null ? '' : x).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const health = (syn.account_health || a.overall_risk || 'HEALTHY').toString().toUpperCase();
const isCrit = health.indexOf('CRIT') === 0;
const isWarn = health.indexOf('AT') === 0;
const hBg = isCrit ? '#FDECEC' : isWarn ? '#FFF6E6' : '#EAF5EC';
const hFg = isCrit ? '#B42318' : isWarn ? '#B25E09' : '#1E7A46';

const deltaTxt = (v) => v == null ? '' : (v >= 0 ? '+' + v : '' + v);

const objCards = sc.map(o => {
  const aj = synByKey[o.key] || {};
  const ok = o.status === 'on track';
  const pill = o.status === 'no data' ? '#707070' : (ok ? '#1E7A46' : '#B42318');
  const probes = (aj.probe_questions || []).map(q => `<li style="margin:2px 0">${esc(q)}</li>`).join('');
  return `<div style="border:1px solid #E4E6E5;border-radius:10px;padding:16px;margin:10px 0">
    <div style="display:flex;justify-content:space-between;align-items:baseline">
      <strong style="color:#212721;font-size:15px">${esc(o.metric)}</strong>
      <span style="color:${pill};font-size:12px;font-weight:600;text-transform:uppercase">${esc(o.status)}</span>
    </div>
    <div style="font-size:13px;color:#212721;margin-top:6px">Actual <strong>${o.actual != null ? o.actual + '%' : 'N/A'}</strong> vs target ${o.target}% (${esc(o.direction)})</div>
    <div style="font-size:12px;color:#707070;margin-top:6px">Benchmark — your accounts ${o.benchmark_assigned != null ? o.benchmark_assigned + '%' : '—'} (${deltaTxt(o.vs_assigned)}) · company ${o.benchmark_company != null ? o.benchmark_company + '%' : '—'} (${deltaTxt(o.vs_company)})</div>
    ${aj.benchmark_commentary ? `<div style="font-size:12px;color:#707070;margin-top:4px">${esc(aj.benchmark_commentary)}</div>` : ''}
    ${aj.talking_point ? `<div style="font-size:13px;color:#212721;margin-top:8px"><strong>Talking point:</strong> ${esc(aj.talking_point)}</div>` : ''}
    <div style="font-size:11px;color:#9098A0;margin-top:8px">Provenance: ${esc(o.provenance)}</div>
    ${probes ? `<div style="font-size:12px;color:#707070;margin-top:6px"><strong>Probe:</strong><ul style="margin:4px 0 0 18px;padding:0">${probes}</ul></div>` : ''}
  </div>`;
}).join('') || '<p style="color:#707070;font-size:13px">No objectives selected.</p>';

const agenda = (syn.call_agenda || []).map((x, i) => `<li style="margin:3px 0">${esc(x)}</li>`).join('');
const flagsHtml = (a.flags || []).map(f => `<div style="border-left:3px solid #B42318;background:#FDECEC;padding:10px 14px;margin:8px 0;border-radius:6px"><strong style="color:#B42318">${esc(f.flag)}</strong><br><span style="font-size:13px;color:#212721">${esc(f.detail || '')}</span><br><span style="font-size:12px;color:#707070">${esc(f.value)} vs threshold ${esc(f.threshold)}</span></div>`).join('') || '<p style="color:#707070;font-size:13px">No red flags this period.</p>';
const issues = (s.top_issue_categories || []).join(' · ') || 'N/A';

const html = `<!DOCTYPE html><html><body style="margin:0;background:#F6F8FA;font-family:Inter,-apple-system,Segoe UI,Roboto,sans-serif">
<div style="max-width:680px;margin:0 auto;padding:24px">
  <div style="background:#FFFFFF;border:1px solid #E4E6E5;border-radius:12px;overflow:hidden">
    <div style="padding:24px 28px;border-bottom:1px solid #E4E6E5">
      <div style="color:#0068D9;font-size:12px;font-weight:700;letter-spacing:.04em">Docebo · TAM Pre-Call Intelligence</div>
      <div style="color:#212721;font-size:22px;font-weight:700;margin-top:6px">${esc(d.client)} — Pre-Call Briefing</div>
      <div style="color:#707070;font-size:13px;margin-top:4px">${d.tam_name ? 'TAM: ' + esc(d.tam_name) + ' · ' : ''}Last ${esc(d.lookback_days)} days</div>
    </div>
    <div style="padding:24px 28px">
      <div style="background:${hBg};color:${hFg};border-radius:8px;padding:12px 16px;font-weight:600;margin-bottom:18px">Account health: ${esc(health)} &nbsp;·&nbsp; ${a.alert_count || 0} alerts &nbsp;·&nbsp; Sentiment ${s.sentiment_score != null ? s.sentiment_score : 'N/A'}/10</div>
      ${syn.executive_summary ? `<p style="font-size:14px;line-height:1.7;color:#212721;margin:0 0 18px">${esc(syn.executive_summary)}</p>` : ''}
      <h3 style="font-size:13px;color:#0068D9;text-transform:uppercase;letter-spacing:.04em;margin:18px 0 4px">Objectives</h3>
      ${objCards}
      ${agenda ? `<h3 style="font-size:13px;color:#0068D9;text-transform:uppercase;letter-spacing:.04em;margin:22px 0 4px">Call agenda</h3><ol style="margin:0 0 0 18px;padding:0;color:#212721;font-size:13px">${agenda}</ol>` : ''}
      <h3 style="font-size:13px;color:#0068D9;text-transform:uppercase;letter-spacing:.04em;margin:22px 0 4px">Red flags</h3>
      ${flagsHtml}
      <h3 style="font-size:13px;color:#0068D9;text-transform:uppercase;letter-spacing:.04em;margin:22px 0 4px">Support sentiment</h3>
      <p style="font-size:13px;color:#212721;margin:0 0 4px">Score ${s.sentiment_score != null ? s.sentiment_score : 'N/A'}/10 (${esc(s.sentiment_label || 'N/A')}) · Top issues: ${esc(issues)}</p>
      <p style="font-size:13px;color:#212721;margin:0"><strong>Recommendation:</strong> ${esc(s.tam_recommendation || 'N/A')}</p>
      <p style="color:#9098A0;font-size:11px;margin-top:24px">Generated by the TAM Pre-Call Intelligence workflow · n8n</p>
    </div>
  </div>
</div></body></html>`;

return [{ json: { ...d, email_html: html } }];"""

def code_node(node_id, name, code, pos):
    return {
        "parameters": {"jsCode": code},
        "id": node_id,
        "name": name,
        "type": "n8n-nodes-base.code",
        "typeVersion": 2,
        "position": pos,
    }

nodes = [
    {
        "parameters": {
            "httpMethod": "POST",
            "path": "tam-precall-v2",
            "responseMode": "responseNode",
            "options": {"allowedOrigins": "*"},
        },
        "id": "1d379ffa-8186-4389-8de8-542ec06e0f26",
        "name": "Webhook: TAM Form",
        "type": "n8n-nodes-base.webhook",
        "typeVersion": 2,
        "position": [-688, 1152],
        "webhookId": "9a3e7c11-7c4f-4b2a-9b1e-2f6d5c8a1b20",
    },
    code_node("d55c6d12-e4db-47f2-8fc6-c5fd05c1eac3", "Parse & Structure Payload", PARSE, [-464, 1152]),
    code_node("ec875c38-9e15-46f3-ad51-32098b1988d8", "B1: Fetch & Compute Metrics", B1, [-240, 1152]),
    code_node("7fc0854f-a3e4-45fc-aa68-9ed6cad45d73", "B2: Compute Red Alerts", B2, [-16, 1152]),
    {
        "parameters": {"url": "https://6a209182e96c1d13b5879ebf.mockapi.io/tickets", "options": {}},
        "id": "f8dae9a6-c71a-4098-9622-89fc221e0cec",
        "name": "B3: Fetch Support Tickets",
        "type": "n8n-nodes-base.httpRequest",
        "typeVersion": 4,
        "position": [208, 1152],
    },
    code_node("04bec2e7-e2d2-434b-9fb7-6aa93734a24b", "B3: Prepare Ticket Text", B3_PREP, [432, 1152]),
    code_node("fef67763-056e-41fe-aaa1-86352c95ea65", "B3: Claude — Analyze Tickets", B3_CLAUDE, [656, 1152]),
    code_node("07e83477-8277-40d2-83be-f4575a60f823", "B4: Compute Positive Wins", B4, [880, 1152]),
    code_node("1add664a-ed42-4db1-8604-cc73c430ac4c", "Merge All Branches", MERGE, [1104, 1152]),
    code_node("a1b2c3d4-0004-4004-8004-000000000004", "Build Objective Scorecard", SCORECARD, [1328, 1152]),
    code_node("2cfb676f-50f4-46d6-850b-4fa63d430c2c", "Claude: Generate TAM Briefing", BRIEFING, [1552, 1152]),
    code_node("f2975d89-1c33-49ff-b1b6-295834a679bb", "Attach Briefing to Payload", ATTACH, [1776, 1152]),
    {
        "parameters": {
            "respondWith": "json",
            "responseBody": "={{ $json }}",
            "options": {
                "responseHeaders": {
                    "entries": [
                        {"name": "Access-Control-Allow-Origin", "value": "*"},
                        {"name": "Content-Type", "value": "application/json"},
                    ]
                }
            },
        },
        "id": "a1b2c3d4-0001-4001-8001-000000000001",
        "name": "Respond: Dashboard JSON",
        "type": "n8n-nodes-base.respondToWebhook",
        "typeVersion": 1,
        "position": [2000, 1152],
    },
    code_node("971e3fb8-f490-4c89-8381-8f2f3e18646c", "Build CSV Rows", BUILD_CSV, [2224, 1024]),
    {
        "parameters": {"operation": "csv"},
        "id": "80e948cc-0701-4475-89cd-28be701d75ba",
        "name": "Output: Write CSV (Tableau-ready)",
        "type": "n8n-nodes-base.spreadsheetFile",
        "typeVersion": 2,
        "position": [2448, 1024],
    },
    {
        "parameters": {
            "conditions": {
                "options": {"caseSensitive": True, "leftValue": "", "typeValidation": "loose"},
                "conditions": [
                    {
                        "id": "cond-email-1",
                        "leftValue": "={{ $json.report_email }}",
                        "rightValue": "",
                        "operator": {"type": "string", "operation": "notEmpty", "singleValue": True},
                    }
                ],
                "combinator": "and",
            },
            "options": {},
        },
        "id": "a1b2c3d4-0002-4002-8002-000000000002",
        "name": "Has Report Email?",
        "type": "n8n-nodes-base.if",
        "typeVersion": 2,
        "position": [2224, 1280],
    },
    code_node("a1b2c3d4-0003-4003-8003-000000000003", "Build Email HTML", BUILD_EMAIL, [2448, 1280]),
    {
        "parameters": {
            "sendTo": "={{ $json.report_email }}",
            "subject": "=Pre-Call Brief: {{ $json.client }} — {{ ($json.red_alerts.overall_risk || 'healthy').toUpperCase() }}",
            "message": "={{ $json.email_html }}",
            "options": {},
        },
        "id": "60160119-cc9f-4fd6-9a09-46607798e8a4",
        "name": "Output: Send Email Digest",
        "type": "n8n-nodes-base.gmail",
        "typeVersion": 2.1,
        "position": [2672, 1280],
        "webhookId": "44d314a8-e1d9-4f02-8bf1-9f891987c31c",
        "credentials": {"gmailOAuth2": {"id": "mOJAwHdpLqANnkbX", "name": "Gmail account 3"}},
    },
]

def conn(target, index=0):
    return {"node": target, "type": "main", "index": index}

connections = {
    "Webhook: TAM Form": {"main": [[conn("Parse & Structure Payload")]]},
    "Parse & Structure Payload": {"main": [[conn("B1: Fetch & Compute Metrics")]]},
    "B1: Fetch & Compute Metrics": {"main": [[conn("B2: Compute Red Alerts")]]},
    "B2: Compute Red Alerts": {"main": [[conn("B3: Fetch Support Tickets")]]},
    "B3: Fetch Support Tickets": {"main": [[conn("B3: Prepare Ticket Text")]]},
    "B3: Prepare Ticket Text": {"main": [[conn("B3: Claude — Analyze Tickets")]]},
    "B3: Claude — Analyze Tickets": {"main": [[conn("B4: Compute Positive Wins")]]},
    "B4: Compute Positive Wins": {"main": [[conn("Merge All Branches")]]},
    "Merge All Branches": {"main": [[conn("Build Objective Scorecard")]]},
    "Build Objective Scorecard": {"main": [[conn("Claude: Generate TAM Briefing")]]},
    "Claude: Generate TAM Briefing": {"main": [[conn("Attach Briefing to Payload")]]},
    "Attach Briefing to Payload": {"main": [[conn("Respond: Dashboard JSON")]]},
    "Respond: Dashboard JSON": {"main": [[conn("Build CSV Rows"), conn("Has Report Email?")]]},
    "Build CSV Rows": {"main": [[conn("Output: Write CSV (Tableau-ready)")]]},
    "Has Report Email?": {"main": [[conn("Build Email HTML")], []]},
    "Build Email HTML": {"main": [[conn("Output: Send Email Digest")]]},
}

workflow = {
    "name": "TAM Pre-Call Intelligence v2 (tam-precall-v2)",
    "nodes": nodes,
    "pinData": {},
    "connections": connections,
    "active": True,
    "settings": {"executionOrder": "v1"},
    "versionId": "c0de0002-aaaa-bbbb-cccc-000000000002",
    "meta": {
        "templateCredsSetupCompleted": True,
        "instanceId": "ce5b67437c7c7a0bed753cd892d628abfffcdf95394a00aee4ac67d43e819091",
    },
    "id": "tamPreCallV2wf01",
    "tags": [
        {"updatedAt": "2026-06-03T21:26:48.806Z", "createdAt": "2026-06-03T21:26:48.806Z", "id": "YrZH6orfOUebFpNn", "name": "Docebo"},
        {"updatedAt": "2026-06-03T21:26:48.814Z", "createdAt": "2026-06-03T21:26:48.814Z", "id": "lPzYcHr3r7yMefpt", "name": "TAM"},
    ],
}

out = "/Users/rishiuniyal/Downloads/TAM Pre-Call Intelligence v2 (tam-precall-v2).json"
with open(out, "w") as f:
    json.dump(workflow, f, indent=2, ensure_ascii=False)

# validate round-trip
with open(out) as f:
    json.load(f)
print("OK written:", out)
print("nodes:", len(nodes))
