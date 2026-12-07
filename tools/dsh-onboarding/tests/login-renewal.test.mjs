import test from 'node:test';
import assert from 'node:assert/strict';
import {mkdtemp,readFile,writeFile,rm,access} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {createSetupServer} from '../server.mjs';
import {initialOverlayState,overlayView} from '../overlay-state.mjs';

const TOKEN = 'jc_' + '1'.repeat(64);
const PILOT = 'jc_' + '2'.repeat(64);
const DAY = 86400000;

async function waitFor(read, timeout = 5000) {
  const started = Date.now();
  for (;;) {
    try { const value = await read(); if (value) return value; } catch {}
    if (Date.now() - started > timeout) throw Error('timed out waiting for auth state');
    await new Promise(resolve => setTimeout(resolve, 25));
  }
}
async function exists(path) { try { await access(path); return true; } catch { return false; } }

async function fixture(t, { renew, account, lifetimeRecord, renewRecord } = {}) {
  const stateDir = await mkdtemp(join(tmpdir(), 'jinbao-login-renewal-'));
  const values = new Map([['JINBAO_SERVICE_TOKEN', TOKEN]]);
  const credentials = { resolve: async key => values.has(key) ? { value: values.get(key) } : undefined, set: async (key, value) => { values.set(key, value); }, unset: async key => { values.delete(key); } };
  await writeFile(join(stateDir, 'cloud-login.json'), JSON.stringify(lifetimeRecord ?? { expiresAt: Date.now() + 6 * DAY, renewAfter: Date.now() - 1000 }));
  if (renewRecord) await writeFile(join(stateDir, 'cloud-renew.json'), JSON.stringify(renewRecord));
  const calls = [];
  const fetchImpl = async (url, opts = {}) => {
    const path = new URL(url).pathname;
    calls.push({ path, body: typeof opts.body === 'string' ? JSON.parse(opts.body) : null });
    if (path === '/desktop/auth/session/renew') return Response.json(renew ?? { error: 'invalid_or_expired_code' }, { status: 401 });
    if (path === '/desktop/account') return account ?? Response.json({ authenticated: true, loginMethod: 'ip-pilot' });
    if (path === '/desktop/auth/email/capabilities') return Response.json({ enabled: true });
    if (path === '/desktop/auth/wechat/capabilities') return Response.json({ enabled: false });
    if (path === '/desktop/auth/ip/register') return Response.json({ sessionToken: PILOT, expiresIn: 604800, nickname: '体验用户 04', seat: 4, seats: 30, modelLimit: 100000000 });
    return Response.json({});
  };
  const setup = await createSetupServer({ credentials, stateDir, port: 0, fetchImpl });
  t.after(async () => { await setup.close().catch(() => {}); await rm(stateDir, { recursive: true, force: true, maxRetries: 3 }); });
  const [base, nonce] = setup.url.split('/#');
  const request = (path, body) => fetch(base + path, { method: body === undefined ? 'GET' : 'POST', headers: { 'X-Jinbao-Setup': nonce, 'Content-Type': 'application/json' }, ...(body === undefined ? {} : { body: JSON.stringify(body) }) });
  const lifetime = () => request('/api/login-lifetime').then(response => response.json());
  return { setup, stateDir, values, calls, request, lifetime };
}

test('renew 401 plus account 401 marks the login as invalid and surfaces it', async t => {
  const { setup, stateDir, lifetime } = await fixture(t, { account: Response.json({ error: 'invalid_or_expired_code' }, { status: 401 }) });
  const data = await waitFor(async () => { const value = await lifetime(); return value.state === 'invalid' ? value : null; });
  assert.equal(data.reauthRequired, true);
  assert.equal(data.tokenUsable, false);
  assert.equal(data.code, 'invalid_or_expired_code');
  const saved = JSON.parse(await readFile(join(stateDir, 'cloud-renew.json'), 'utf8'));
  assert.equal(saved.state, 'invalid');
  assert.equal(saved.code, 'invalid_or_expired_code');
  const view = await waitFor(async () => { const snapshot = setup.view(); return snapshot.authRequired ? snapshot : null; });
  assert.match(view.advice, /登录已失效/);
  assert.match(view.authError, /重新登录/);
});

test('a revoked token is caught at startup even before its renewal window opens', async t => {
  const { setup, calls, lifetime } = await fixture(t, {
    lifetimeRecord: { expiresAt: Date.now() + 6 * DAY, renewAfter: Date.now() + 5 * DAY },
    account: Response.json({ error: 'invalid_or_expired_code' }, { status: 401 }),
  });
  const data = await waitFor(async () => { const value = await lifetime(); return value.state === 'invalid' ? value : null; });
  assert.equal(data.reauthRequired, true);
  assert.equal(data.tokenUsable, false);
  assert.equal(calls.some(call => call.path === '/desktop/auth/session/renew'), false, 'renewal is not due yet');
  assert.equal(calls.some(call => call.path === '/desktop/account'), true);
  const view = await waitFor(async () => { const snapshot = setup.view(); return snapshot.authRequired ? snapshot : null; });
  assert.match(view.advice, /登录已失效/);
});

test('renew 401 but account still works keeps the login usable and does not demand re-login', async t => {
  const { setup, lifetime } = await fixture(t, { account: Response.json({ authenticated: true }) });
  const data = await waitFor(async () => { const value = await lifetime(); return value.state === 'expired' ? value : null; });
  assert.equal(data.reauthRequired, false);
  assert.equal(data.tokenUsable, true);
  assert.equal(data.state, 'expired');
  await new Promise(resolve => setTimeout(resolve, 250));
  assert.equal(setup.view().authRequired, false);
  assert.doesNotMatch(setup.view().advice, /登录已失效/);
});

test('a stale re-login record is cleared at startup when the token still works', async t => {
  const { stateDir, lifetime } = await fixture(t, {
    lifetimeRecord: { expiresAt: Date.now() + 6 * DAY, renewAfter: Date.now() + 5 * DAY },
    account: Response.json({ authenticated: true }),
    renewRecord: { state: 'expired', at: Date.now() - 60000, status: 401, failures: 3 },
  });
  const data = await waitFor(async () => { const value = await lifetime(); return value.state === 'idle' ? value : null; });
  assert.equal(data.reauthRequired, false);
  assert.equal(data.tokenUsable, true);
  // 内存状态先变成 idle，落盘的 cloud-renew.json 是随后异步删掉的；等两边都收敛。
  await waitFor(async () => !(await exists(join(stateDir, 'cloud-renew.json'))));
  assert.equal(await exists(join(stateDir, 'cloud-renew.json')), false);
});

test('a fresh login clears the stale re-login banner and renew failure record', async t => {
  const { setup, stateDir, values, request, lifetime } = await fixture(t, { account: Response.json({ error: 'invalid_or_expired_code' }, { status: 401 }) });
  await waitFor(async () => (await lifetime()).state === 'invalid');
  const approved = await (await request('/api/login/ip', {})).json();
  assert.deepEqual(approved, { status: 'approved', nickname: '体验用户 04', seat: 4, seats: 30, modelLimit: 100000000 });
  assert.equal(values.get('JINBAO_SERVICE_TOKEN'), PILOT);
  const data = await lifetime();
  assert.equal(data.state, 'idle');
  assert.equal(data.reauthRequired, false);
  assert.equal(data.tokenUsable, true);
  assert.equal(await exists(join(stateDir, 'cloud-renew.json')), false);
  // 续期结果落盘也要被清掉：否则重启后会从磁盘恢复成“需要重新登录”。
  await new Promise(resolve => setTimeout(resolve, 250));
  const view = setup.view();
  assert.equal(view.authRequired, false);
  assert.equal(view.authError, '');
});

test('a 401 model task can mark the login invalid without waiting for the renewal timer', async t => {
  const { setup, lifetime } = await fixture(t, { account: Response.json({ error: 'invalid_or_expired_code' }, { status: 401 }) });
  await waitFor(async () => (await lifetime()).state === 'invalid');
  // 模拟第一局里模型请求实测 401：即使续期还没跑，也要立刻提示重新登录。
  const marked = await setup.markAuthInvalid('login_required');
  assert.equal(marked.state, 'invalid');
  assert.equal(marked.code, 'login_required');
  const data = await lifetime();
  assert.equal(data.reauthRequired, true);
  assert.equal(data.tokenUsable, false);
  const view = await waitFor(async () => { const snapshot = setup.view(); return snapshot.authRequired ? snapshot : null; });
  assert.match(view.advice, /登录已失效/);
});

test('the overlay projection only treats a server-verified invalid token as a login failure', () => {
  const waiting = initialOverlayState();
  assert.equal(overlayView(waiting).authRequired, false);
  assert.match(overlayView(waiting).advice, /等待进入游戏/);
  const blocked = { ...initialOverlayState(), authRequired: true };
  assert.equal(overlayView(blocked).authRequired, true);
  assert.match(overlayView(blocked).advice, /登录已失效，请在设置页重新登录/);
});
