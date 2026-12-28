#!/usr/bin/env node
// play.mjs — Google Play Developer API helper. Zero dependencies (Node >= 18).
// Auth: service-account JSON key at $PLAY_SA_KEY or ~/.secrets/play-publisher.json.
// Writes are DRY-RUN by default (edit is validated, then discarded). Pass --commit to apply.
// Production writes additionally require --yes-production (only after the person said yes to that release).
//
// Usage: node play.mjs <command> <package> [flags]
//   status   <pkg>                                     tracks + releases
//   upload   <pkg> --aab <file> --track <t> [--rollout 0.2] [--status completed|draft] [--name N]
//                  [--notes "text" | --notes-file f] [--lang en-US]
//   promote  <pkg> --from <t> --to <t> [--version-code N] [--rollout 0.2] [--notes ...]
//                  [--listing-file l.json] [--feature-graphic fg.png] [--screenshots dir]   (same edit)
//   listing  <pkg> [--lang en-US]                      show the store listing (read only)
//   listing  <pkg> [--listing-file l.json] [--feature-graphic fg.png] [--screenshots dir]   change it (public: needs --yes-production)
//                  l.json = {"title": "...", "shortDescription": "...", "fullDescription": "..."}, any subset
//   rollout  <pkg> --track <t> (--fraction 0.5 | --complete)
//   halt     <pkg> --track <t>
//   resume   <pkg> --track <t>                         halted -> inProgress (same fraction)
//   reviews  <pkg> [--max 20]                          recent reviews with text (API returns ~last 7 days)
//   reply    <pkg> --review-id <id> --text "..."       (always live — needs the person's yes)
//   vitals   <pkg> [--days 7]                          crash + ANR rate (Play Developer Reporting API)
// Common write flags: --commit  --yes-production  --not-for-review (changesNotSentForReview=true)

import { createSign } from 'node:crypto';
import { readFileSync, existsSync, readdirSync } from 'node:fs';
import { homedir } from 'node:os';
import { join } from 'node:path';

const PUB = 'https://androidpublisher.googleapis.com/androidpublisher/v3/applications';
const UPLOAD = 'https://androidpublisher.googleapis.com/upload/androidpublisher/v3/applications';
const REP = 'https://playdeveloperreporting.googleapis.com/v1beta1/apps';
const SCOPES = 'https://www.googleapis.com/auth/androidpublisher https://www.googleapis.com/auth/playdeveloperreporting';

// ---------- args ----------
const [, , cmd, pkg, ...rest] = process.argv;
const flags = {};
for (let i = 0; i < rest.length; i++) {
  const a = rest[i];
  if (!a.startsWith('--')) die(`unexpected argument: ${a}`);
  const k = a.slice(2);
  const next = rest[i + 1];
  if (next === undefined || next.startsWith('--')) flags[k] = true;
  else { flags[k] = next; i++; }
}
function die(msg) { console.error(`error: ${msg}`); process.exit(1); }
if (!cmd || cmd === 'help' || cmd === '--help') {
  console.log(readFileSync(new URL(import.meta.url)).toString().split('\n').filter(l => l.startsWith('//')).map(l => l.slice(3)).join('\n'));
  process.exit(0);
}
if (!pkg || pkg.startsWith('--')) die('package name required, e.g. com.example.myapp');

// ---------- auth ----------
async function token() {
  const keyPath = process.env.PLAY_SA_KEY || join(homedir(), '.secrets', 'play-publisher.json');
  if (!existsSync(keyPath)) die(`service-account key not found at ${keyPath} (set PLAY_SA_KEY)`);
  const key = JSON.parse(readFileSync(keyPath, 'utf8'));
  const b64 = o => Buffer.from(typeof o === 'string' ? o : JSON.stringify(o)).toString('base64url');
  const now = Math.floor(Date.now() / 1000);
  const unsigned = `${b64({ alg: 'RS256', typ: 'JWT' })}.${b64({ iss: key.client_email, scope: SCOPES, aud: key.token_uri, iat: now, exp: now + 3600 })}`;
  const sig = createSign('RSA-SHA256').update(unsigned).sign(key.private_key).toString('base64url');
  const res = await fetch(key.token_uri, {
    method: 'POST',
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    body: new URLSearchParams({ grant_type: 'urn:ietf:params:oauth:grant-type:jwt-bearer', assertion: `${unsigned}.${sig}` }),
  });
  const j = await res.json();
  if (!res.ok) die(`token exchange failed: ${JSON.stringify(j)}`);
  return j.access_token;
}
let TOKEN;
async function api(method, url, body, contentType = 'application/json') {
  TOKEN ??= await token();
  const res = await fetch(url, {
    method,
    headers: { Authorization: `Bearer ${TOKEN}`, ...(body !== undefined ? { 'Content-Type': contentType } : {}) },
    body: body === undefined ? undefined : (contentType === 'application/json' ? JSON.stringify(body) : body),
  });
  const text = await res.text();
  if (!res.ok) throw new Error(`${method} ${url.replace(/\?.*/, '')} -> ${res.status}: ${text}`);
  return text ? JSON.parse(text) : {};
}

// ---------- edits ----------
const edit = {
  open: () => api('POST', `${PUB}/${pkg}/edits`, {}).then(e => e.id),
  tracks: id => api('GET', `${PUB}/${pkg}/edits/${id}/tracks`).then(r => r.tracks || []),
  track: (id, t) => api('GET', `${PUB}/${pkg}/edits/${id}/tracks/${t}`),
  putTrack: (id, t, releases) => api('PUT', `${PUB}/${pkg}/edits/${id}/tracks/${t}`, { track: t, releases }),
  discard: id => api('DELETE', `${PUB}/${pkg}/edits/${id}`).catch(() => {}),
};
async function finish(id, touchesProduction) {
  if (touchesProduction && flags.commit && !flags['yes-production']) {
    await edit.discard(id);
    die('production change needs --yes-production (only after the person said yes to this exact version). Nothing was applied.');
  }
  await api('POST', `${PUB}/${pkg}/edits/${id}:validate`);
  if (!flags.commit) {
    await edit.discard(id);
    console.log('DRY RUN: edit validated OK and discarded. Re-run with --commit to apply.');
    return;
  }
  const q = flags['not-for-review'] ? '?changesNotSentForReview=true' : '';
  await api('POST', `${PUB}/${pkg}/edits/${id}:commit${q}`);
  console.log(`COMMITTED.${q ? ' Changes NOT sent for review — send them from Play Console > Publishing overview.' : ''}`);
}

function notes() {
  const text = flags['notes-file'] ? readFileSync(flags['notes-file'], 'utf8').trim() : (typeof flags.notes === 'string' ? flags.notes : null);
  if (text == null) return undefined;
  if (text.length > 500) die(`release notes are ${text.length} chars (Play max 500)`);
  return [{ language: flags.lang || 'en-US', text }];
}
function fraction() {
  if (flags.rollout === undefined) return undefined;
  const f = Number(flags.rollout);
  if (!(f > 0 && f <= 1)) die('--rollout must be a fraction in (0, 1], e.g. 0.2 for 20%');
  return f;
}
// Build the new releases list for a track the way Play Console does: a new completed release replaces
// everything; a staged (inProgress) release keeps the current completed one serving everyone else;
// a draft is added next to whatever is live.
function merge(existing, rel) {
  const live = (existing || []).filter(r => r.status === 'completed');
  if (rel.status === 'completed') return [rel];
  if (rel.status === 'draft') return [...(existing || []).filter(r => r.status !== 'draft'), rel];
  return [...live, rel];
}
function newRelease(versionCodes, n) {
  const f = fraction();
  const status = flags.status || (f !== undefined && f < 1 ? 'inProgress' : 'completed');
  const rel = { versionCodes: versionCodes.map(String), status };
  if (status === 'inProgress') rel.userFraction = f ?? die('inProgress needs --rollout <fraction>');
  if (flags.name) rel.name = flags.name;
  if (n) rel.releaseNotes = n;
  return rel;
}
// Store listing text and feature graphic, put into an open edit. Returns true when something changed.
// The listing is public the moment the edit commits, so callers treat it like a production change.
async function applyListing(id) {
  const lang = flags.lang || 'en-US';
  let changed = false;
  if (flags['listing-file']) {
    const L = JSON.parse(readFileSync(flags['listing-file'], 'utf8'));
    const cur = await api('GET', `${PUB}/${pkg}/edits/${id}/listings/${lang}`).catch(() => ({}));
    const next = { language: lang };
    for (const [k, max] of [['title', 30], ['shortDescription', 80], ['fullDescription', 4000]]) {
      next[k] = L[k] ?? cur[k];
      if (next[k] == null) die(`listing ${k} is missing`);
      if (next[k].length > max) die(`listing ${k} is ${next[k].length} chars (Play max ${max})`);
      const same = next[k] === cur[k];
      console.log(`${k}: ${same ? 'unchanged' : 'CHANGES'} (${(cur[k] || '').length} -> ${next[k].length} chars)${same ? '' : `\n    was: ${(cur[k] || '').split('\n')[0].slice(0, 90)}\n    now: ${next[k].split('\n')[0].slice(0, 90)}`}`);
      if (!same) changed = true;
    }
    if (L.video ?? cur.video) next.video = L.video ?? cur.video;
    await api('PUT', `${PUB}/${pkg}/edits/${id}/listings/${lang}`, next);
  }
  if (flags['feature-graphic']) {
    const f = flags['feature-graphic'];
    if (!existsSync(f) || !/\.png$/i.test(f)) die(`feature graphic must be an existing .png: ${f}`);
    await api('DELETE', `${PUB}/${pkg}/edits/${id}/listings/${lang}/featureGraphic`);
    const r = await api('POST', `${UPLOAD}/${pkg}/edits/${id}/listings/${lang}/featureGraphic?uploadType=media`, readFileSync(f), 'image/png');
    console.log(`featureGraphic: replaced (sha256 ${r.image?.sha256})`);
    changed = true;
  }
  if (flags.screenshots) {
    // Every .png in the folder, in file-name order, replaces all phone screenshots.
    const dir = flags.screenshots;
    const files = existsSync(dir) ? readdirSync(dir).filter(n => /\.png$/i.test(n)).sort() : [];
    if (files.length < 2 || files.length > 8) die(`--screenshots needs 2 to 8 .png files in ${dir} (found ${files.length})`);
    await api('DELETE', `${PUB}/${pkg}/edits/${id}/listings/${lang}/phoneScreenshots`);
    for (const n of files) await api('POST', `${UPLOAD}/${pkg}/edits/${id}/listings/${lang}/phoneScreenshots?uploadType=media`, readFileSync(join(dir, n)), 'image/png');
    console.log(`phoneScreenshots: replaced with ${files.length} (${files.join(', ')})`);
    changed = true;
  }
  return changed;
}

const fmt = r => `  - ${r.name || '(no name)'} | codes ${(r.versionCodes || []).join(',')} | ${r.status}${r.userFraction ? ` ${Math.round(r.userFraction * 1000) / 10}%` : ''}${r.releaseNotes ? ` | notes: ${r.releaseNotes.map(x => x.language).join(',')}` : ''}`;

// ---------- commands ----------
const commands = {
  async status() {
    const id = await edit.open();
    const tracks = await edit.tracks(id);
    await edit.discard(id);
    for (const t of tracks) {
      console.log(`${t.track}:`);
      if (!t.releases?.length) console.log('  (empty)');
      for (const r of t.releases || []) console.log(fmt(r));
    }
  },

  async upload() {
    if (!flags.aab || !flags.track) die('upload needs --aab <file> --track <track>');
    if (!existsSync(flags.aab)) die(`no such file: ${flags.aab}`);
    const id = await edit.open();
    const bytes = readFileSync(flags.aab);
    console.log(`uploading ${flags.aab} (${(bytes.length / 1048576).toFixed(1)} MB)...`);
    const b = await api('POST', `${UPLOAD}/${pkg}/edits/${id}/bundles?uploadType=media`, bytes, 'application/octet-stream');
    console.log(`uploaded versionCode ${b.versionCode} (sha256 ${b.sha256})`);
    const cur = await edit.track(id, flags.track).catch(() => ({ releases: [] }));
    const releases = merge(cur.releases, newRelease([b.versionCode], notes()));
    await edit.putTrack(id, flags.track, releases);
    console.log(`${flags.track} will be:`); releases.forEach(r => console.log(fmt(r)));
    await finish(id, flags.track === 'production');
  },

  async promote() {
    if (!flags.from || !flags.to) die('promote needs --from <track> --to <track>');
    const id = await edit.open();
    const src = await edit.track(id, flags.from);
    const pick = flags['version-code']
      ? (src.releases || []).find(r => r.versionCodes?.includes(String(flags['version-code'])))
      : (src.releases || []).find(r => r.status === 'completed') || src.releases?.[0];
    if (!pick) { await edit.discard(id); die(`no matching release on ${flags.from}`); }
    const rel = newRelease(pick.versionCodes, notes() || pick.releaseNotes);
    if (!flags.name && pick.name) rel.name = pick.name;
    const cur = await edit.track(id, flags.to).catch(() => ({ releases: [] }));
    const releases = merge(cur.releases, rel);
    await edit.putTrack(id, flags.to, releases);
    console.log(`${flags.to} will be:`); releases.forEach(r => console.log(fmt(r)));
    const listed = await applyListing(id);
    await finish(id, flags.to === 'production' || listed);
  },

  async listing() {
    const id = await edit.open();
    const lang = flags.lang || 'en-US';
    if (!flags['listing-file'] && !flags['feature-graphic'] && !flags.screenshots) {
      const l = await api('GET', `${PUB}/${pkg}/edits/${id}/listings/${lang}`);
      const fg = await api('GET', `${PUB}/${pkg}/edits/${id}/listings/${lang}/featureGraphic`);
      await edit.discard(id);
      console.log(`title (${l.title.length}): ${l.title}\nshortDescription (${l.shortDescription.length}): ${l.shortDescription}\nfullDescription (${l.fullDescription.length}):\n${l.fullDescription}`);
      console.log(`featureGraphic: ${(fg.images || []).map(i => i.sha256).join(', ') || 'none'}`);
      return;
    }
    await applyListing(id);
    await finish(id, true);
  },

  async rollout() { await changeStaged(r => {
    if (flags.complete) { delete r.userFraction; r.status = 'completed'; return; }
    const f = Number(flags.fraction);
    if (!(f > 0 && f < 1)) die('--fraction must be in (0,1); use --complete for 100%');
    if (r.userFraction && f <= r.userFraction) die(`new fraction ${f} must be above current ${r.userFraction}`);
    r.userFraction = f;
  }, ['inProgress']); },
  async halt() { await changeStaged(r => { r.status = 'halted'; }, ['inProgress']); },
  async resume() { await changeStaged(r => { r.status = 'inProgress'; }, ['halted']); },

  async reviews() {
    const r = await api('GET', `${PUB}/${pkg}/reviews?maxResults=${Number(flags.max) || 20}`);
    if (!r.reviews?.length) return console.log('no recent reviews with text (the API only returns roughly the last 7 days)');
    for (const rv of r.reviews) {
      const c = rv.comments.find(x => x.userComment)?.userComment;
      const dev = rv.comments.find(x => x.developerComment)?.developerComment;
      console.log(`[${rv.reviewId}] ${'★'.repeat(c.starRating)} v${c.appVersionName ?? '?'} ${c.reviewerLanguage ?? ''} — ${c.text.trim()}${dev ? `\n    ↳ replied: ${dev.text.trim()}` : ''}`);
    }
  },
  async reply() {
    if (!flags['review-id'] || typeof flags.text !== 'string') die('reply needs --review-id <id> --text "..."');
    if (flags.text.length > 350) die('reply max 350 chars');
    await api('POST', `${PUB}/${pkg}/reviews/${flags['review-id']}:reply`, { replyText: flags.text });
    console.log('reply posted');
  },

  async vitals() {
    const days = Number(flags.days) || 7;
    for (const [set, metrics] of [['crashRateMetricSet', ['crashRate', 'userPerceivedCrashRate', 'distinctUsers']],
                                  ['anrRateMetricSet', ['anrRate', 'userPerceivedAnrRate', 'distinctUsers']]]) {
      const meta = await api('GET', `${REP}/${pkg}/${set}`);
      const end = meta.freshnessInfo?.freshnesses?.find(f => f.aggregationPeriod === 'DAILY')?.latestEndTime;
      if (!end) { console.log(`${set}: no daily data yet`); continue; }
      const e = new Date(Date.UTC(end.year, end.month - 1, end.day));
      const s = new Date(e); s.setUTCDate(s.getUTCDate() - days);
      const dt = d => ({ year: d.getUTCFullYear(), month: d.getUTCMonth() + 1, day: d.getUTCDate(), timeZone: end.timeZone });
      const r = await api('POST', `${REP}/${pkg}/${set}:query`, { timelineSpec: { aggregationPeriod: 'DAILY', startTime: dt(s), endTime: dt(e) }, metrics });
      console.log(`${set.replace('MetricSet', '')} (daily, last ${days}d):`);
      if (!r.rows?.length) console.log('  no rows — Play omits daily vitals when too few users/events to report (API call OK)');
      for (const row of r.rows || []) {
        const d = row.startTime; const v = Object.fromEntries(row.metrics.map(m => [m.metric, m.decimalValue?.value]));
        const pct = x => (x == null ? '—' : `${(Number(x) * 100).toFixed(2)}%`);
        console.log(`  ${d.year}-${String(d.month).padStart(2, '0')}-${String(d.day).padStart(2, '0')}  ${metrics.slice(0, 2).map(m => `${m}=${pct(v[m])}`).join('  ')}  users=${v.distinctUsers ?? '—'}`);
      }
    }
    console.log('Bad-behaviour thresholds: user-perceived crash 1.09%, user-perceived ANR 0.47%.');
  },
};

async function changeStaged(mutate, fromStatuses) {
  if (!flags.track) die('--track required');
  const id = await edit.open();
  const cur = await edit.track(id, flags.track);
  const r = (cur.releases || []).find(x => fromStatuses.includes(x.status));
  if (!r) { await edit.discard(id); die(`no ${fromStatuses.join('/')} release on ${flags.track}`); }
  mutate(r);
  const releases = r.status === 'completed' ? [r] : cur.releases;
  await edit.putTrack(id, flags.track, releases);
  console.log(`${flags.track} will be:`); releases.forEach(x => console.log(fmt(x)));
  await finish(id, flags.track === 'production');
}

if (!commands[cmd]) die(`unknown command "${cmd}" — run: node play.mjs help`);
commands[cmd]().catch(e => { console.error(e.message); process.exit(1); });
