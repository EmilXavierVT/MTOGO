// Reproduce recovery traffic from the actual k6 module without making HTTP calls.
// Run: node --experimental-vm-modules scripts/diagnostics/quarantine_probe.mjs
// Exit 1 means a quarantined lane keeps sending protected reads without a token.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';

const source = readFileSync(new URL('../../loadtest/journey.js', import.meta.url), 'utf8');
let clock = 0;
const requests = [];
const counters = {};
const fixture = {
  customer: {id: 'customer', email: 'customer@example.invalid'},
  courier: {id: 'courier', email: 'courier@example.invalid'},
  owner: {id: 'owner', email: 'owner@example.invalid'},
  password: 'synthetic-fixture', restaurant: 'restaurant', product: 'product', addressId: 'address',
};
class Metric {
  constructor(name) { this.name = name; }
  add(value) { counters[this.name] = (counters[this.name] ?? 0) + value; }
}
const context = vm.createContext({
  __ENV: {LOADTEST_PROFILE: 'full', LOADTEST_URL: 'http://127.0.0.1:17070', LOADTEST_FIXTURES: 'fixture'},
  open: () => JSON.stringify([fixture]), Date: class extends Date { static now() { return clock; } },
});
const http = {
  expectedStatuses: () => () => true,
  request(method, url, body, options) {
    const path = new URL(url).pathname;
    const authorizationPresent = Boolean(options.headers.Authorization);
    let status = 200;
    let data = {};
    if (path === '/api/auth/login') {
      const account = JSON.parse(body).email.split('@')[0];
      data = {token: 'fixture', user: {id: account, role: {customer: 'CUSTOMER', courier: 'COURIER', owner: 'RESTAURANT_OWNER'}[account]}};
    } else if (method === 'POST' && path === '/api/customer/orders') {
      status = 401;
    } else if (!authorizationPresent) {
      status = 401;
    } else if (path === '/api/restaurants') data = [{id: 'restaurant'}];
    else if (path.endsWith('/menus')) data = [{products: [{id: 'product', available: true, priceDkkInclVat: 100}]}];
    else if (path === '/api/customer/addresses') data = [{id: 'address', selectable: true}];
    else if (path === '/api/customer/orders') data = [];
    else if (path === '/api/courier/delivery/active') { status = 204; data = null; }
    requests.push({method, path, authorization_present: authorizationPresent, status, at_ms: clock});
    return {status, error_code: 0, timings: {duration: 0}, json: () => data};
  },
};
const namespaces = {
  'k6/http': {default: http}, 'k6': {sleep: seconds => { clock += seconds * 1000; }},
  'k6/execution': {default: {vu: {idInTest: 1}, scenario: {startTime: 0}}},
  'k6/metrics': {Counter: Metric, Gauge: Metric, Trend: Metric},
  'k6/data': {SharedArray: class { constructor(_name, make) { return make(); } }},
};
const journey = new vm.SourceTextModule(source, {context});
await journey.link(name => {
  const values = namespaces[name];
  return new vm.SyntheticModule(Object.keys(values), function () {
    for (const [key, value] of Object.entries(values)) this.setExport(key, value);
  }, {context});
});
await journey.evaluate();
for (let attempt = 0; attempt < 4; attempt++) journey.namespace.default();
assert.equal(requests.filter(r => r.method === 'POST' && r.path === '/api/customer/orders').length, 1,
  'the failed mutation must never be retried');
assert.equal(counters.journeys_quarantined, 1);
const unauthenticated = requests.filter(r => r.method === 'GET'
  && ['/api/customer/orders', '/api/courier/delivery/active'].includes(r.path) && !r.authorization_present);
console.log(JSON.stringify({
  defect_reproduced: unauthenticated.length > 0,
  login_requests: requests.filter(r => r.path === '/api/auth/login').length,
  unauthenticated_observations: unauthenticated.length,
  checkout_attempts: 1,
  requests,
}, null, 2));
process.exitCode = Number(unauthenticated.length > 0);
