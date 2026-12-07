// Manual transport-free regression against the actual k6 journey module.
// Run: node --experimental-vm-modules loadtest/check-cadence.mjs
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';

const source = readFileSync(new URL('./journey.js', import.meta.url), 'utf8');
for (const mode of ['http', 'timeout', 'validation', 'mutation-and-observation']) {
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
    request(method, url, body) {
      requests.push({method, url, at: clock});
      let status = mode === 'timeout' ? 0 : mode === 'validation' ? 200 : 401;
      let data = {};
      if (mode === 'mutation-and-observation') {
        status = 200;
        if (url.endsWith('/api/auth/login')) {
          const account = JSON.parse(body).email.split('@')[0];
          data = {token: 'fixture', user: {id: account, role: {customer: 'CUSTOMER', courier: 'COURIER', owner: 'RESTAURANT_OWNER'}[account]}};
        } else if (url.endsWith('/api/restaurants')) data = [{id: 'restaurant'}];
        else if (url.endsWith('/menus')) data = [{products: [{id: 'product', available: true, priceDkkInclVat: 100}]}];
        else if (url.includes('/addresses?')) data = [{id: 'address', selectable: true}];
        else status = 500;
      }
      return {status, error_code: status === 0 ? 1050 : 0, timings: {duration: 0}, json: () => data};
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
  for (let attempt = 0; attempt < 3; attempt++) journey.namespace.default();
  for (let index = 1; index < requests.length; index++) {
    assert.equal(requests[index].at - requests[index - 1].at, 1000, `${mode}: exactly one second between requests`);
  }
  if (mode === 'mutation-and-observation') {
    assert.equal(requests.filter(r => r.method === 'POST' && r.url.endsWith('/orders')).length, 1, 'ambiguous checkout is never retried');
    assert.equal(counters.journeys_quarantined, 1);
  } else assert.equal(counters.journeys_incomplete, 3);
  console.log(`${mode}: one-second request cadence and failure accounting verified`);
}
