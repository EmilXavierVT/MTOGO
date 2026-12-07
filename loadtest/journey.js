import http from 'k6/http';
import { sleep } from 'k6';
import exec from 'k6/execution';
import { Counter, Gauge, Trend } from 'k6/metrics';
import { SharedArray } from 'k6/data';

const fixtures = new SharedArray('synthetic identities', () => JSON.parse(open(__ENV.LOADTEST_FIXTURES)));
const smoke = __ENV.LOADTEST_PROFILE === 'smoke';
const base = __ENV.LOADTEST_URL;
if (!/^http:\/\/(host\.docker\.internal|127\.0\.0\.1):17070$/.test(base || '')) {
  throw new Error('Only the managed loopback load-test target is supported');
}
const starts = new Counter('journeys_started');
const completed = new Counter('journeys_completed');
const incomplete = new Counter('journeys_incomplete');
const quarantined = new Counter('journeys_quarantined');
const sessions = new Counter('sessions_authenticated');
const duration = new Trend('api_latency_ms', true);
const wall = new Trend('api_wall_ms', true);
const anchor = new Gauge('loadtest_start_ms');
const stages = [
  {duration: '3m', target: 1}, {duration: '1m', target: 10}, {duration: '2m', target: 10},
  {duration: '1m', target: 100}, {duration: '2m', target: 100},
  {duration: '1m', target: 500}, {duration: '2m', target: 500},
  {duration: '1m', target: 1000}, {duration: '6m', target: 1000},
  {duration: '1m', target: 0},
];
export const options = {
  scenarios: {
    lifecycle: smoke
      ? {executor: 'per-vu-iterations', vus: 1, iterations: 1, maxDuration: '2m', gracefulStop: '30s'}
      : {executor: 'ramping-vus', startVUs: 1, stages, gracefulRampDown: '30s', gracefulStop: '30s'},
  },
  systemTags: ['status', 'method', 'name', 'scenario', 'error_code', 'expected_response'],
  summaryTrendStats: ['count', 'min', 'med', 'p(95)', 'p(99)', 'max'],
  discardResponseBodies: false,
};

const bands = [[180,'hold_1'],[240,'ramp_10'],[360,'hold_10'],[420,'ramp_100'],
  [540,'hold_100'],[600,'ramp_500'],[720,'hold_500'],[780,'ramp_1000'],
  [1140,'hold_1000'],[1200,'ramp_down']];
let tokens = {};
let mutationStarted = false;
let laneQuarantined = false;
function phase() {
  if (smoke) return 'smoke';
  const elapsed = (Date.now() - exec.scenario.startTime) / 1000;
  for (const [end, name] of bands) if (elapsed < end) return name;
  return 'drain';
}
function call(method, endpoint, path, token, body, status, validate) {
  const expected = Array.isArray(status) ? status : [status];
  const start = Date.now();
  const response = http.request(method, base + path, body === null ? null : JSON.stringify(body), {
    headers: {'Content-Type': 'application/json', ...(token ? {Authorization: 'Bearer ' + token} : {})},
    timeout: '30s', redirects: 0, tags: {name: method + ' ' + endpoint},
    responseCallback: http.expectedStatuses(...expected),
  });
  const elapsed = Date.now() - start;
  let data = null;
  let valid = false;
  const httpOk = expected.includes(response.status);
  try {
    data = response.status === 204 ? null : response.json();
    valid = httpOk && validate(data);
  } catch (_) { /* Invalid JSON is a failed response, including HTTP 200. */ }
  const tags = {endpoint, method, phase: phase(), status: String(response.status),
    ok: String(valid), http_ok: String(httpOk),
    error_kind: response.status === 0 ? (response.error_code === 1050 ? 'timeout' : 'transport')
      : !httpOk ? 'http' : !valid ? 'validation' : 'none'};
  duration.add(response.timings.duration, tags);
  wall.add(elapsed, tags);
  sleep(1);
  if (!valid) {
    if (response.status === 401) tokens = {};
    throw new Error(method + ' ' + endpoint + ': ' + tags.error_kind + ' (HTTP ' + response.status + ')');
  }
  return data;
}
function get(endpoint, path, token, validate, status = 200) {
  return call('GET', endpoint, path, token, null, status, validate);
}
function post(endpoint, path, token, body, validate, status = 200) {
  return call('POST', endpoint, path, token, body, status, validate);
}
function login(account, role, password) {
  const result = post('/api/auth/login', '/api/auth/login', null,
    {email: account.email, password}, x => !!x.token && x.user.id === account.id && x.user.role === role);
  return result.token;
}
export default function () {
  anchor.add(exec.scenario.startTime);
  const f = fixtures[exec.vu.idInTest - 1];
  if (!f) throw new Error('Missing unique fixture identity');
  // An ambiguous failed mutation is never retried. Keep that VU observing with reads.
  if (laneQuarantined) {
    try {
      get('/api/customer/orders', '/api/customer/orders', tokens.customer, Array.isArray);
      get('/api/courier/delivery/active', '/api/courier/delivery/active', tokens.courier,
        x => x === null || !!x.orderId, [200, 204]);
    } catch (_) { /* call() already applies the one-second action pause. */ }
    return;
  }
  starts.add(1, {phase: phase()});
  mutationStarted = false;
  try {
    if (!tokens.customer) tokens.customer = login(f.customer, 'CUSTOMER', f.password);
    if (!tokens.courier) tokens.courier = login(f.courier, 'COURIER', f.password);
    if (!tokens.owner) tokens.owner = login(f.owner, 'RESTAURANT_OWNER', f.password);
    if (!tokens.ready) { sessions.add(1, {phase: phase()}); tokens.ready = true; }
    get('/api/restaurants', '/api/restaurants', tokens.customer,
      x => Array.isArray(x) && x.some(r => r.id === f.restaurant));
    const menus = get('/api/restaurants/{restaurantId}/menus', '/api/restaurants/' + f.restaurant + '/menus',
      tokens.customer, x => Array.isArray(x) && x.some(m => m.products.some(p => p.id === f.product && p.available)));
    const product = menus.flatMap(m => m.products).find(p => p.id === f.product);
    get('/api/customer/addresses', '/api/customer/addresses?q=Testvej', tokens.customer,
      x => Array.isArray(x) && x.some(a => a.id === f.addressId && a.selectable));
    mutationStarted = true;
    const order = post('/api/customer/orders', '/api/customer/orders', tokens.customer,
      {restaurantId: f.restaurant, products: [{productId: f.product, quantity: 1}],
        name: 'Synthetic customer', phone: '00000000', addressId: f.addressId,
        acceptedTotal: product.priceDkkInclVat, simulatedPaymentResult: 'APPROVED'},
      x => !!x.id && x.status === 'PENDING' && x.total === 100
        && x.deliveryAddress === 'Testvej 1, 9999 Testby'
        && x.lines.length === 1 && x.lines[0].productId === f.product, 201);
    const orderPath = '/api/customer/orders/' + order.id;
    const ownerPath = '/api/owner/orders/' + order.id;
    const courierPath = '/api/courier/orders/' + order.id + '/delivery';
    get('/api/customer/orders', '/api/customer/orders', tokens.customer,
      x => Array.isArray(x) && x.some(o => o.id === order.id));
    get('/api/customer/orders/{orderId}', orderPath, tokens.customer,
      x => x.id === order.id && x.status === 'PENDING');
    get('/api/owner/orders', '/api/owner/orders', tokens.owner,
      x => Array.isArray(x) && x.some(o => o.id === order.id));
    post('/api/owner/orders/{orderId}/accept', ownerPath + '/accept', tokens.owner, {},
      x => x.id === order.id && x.status === 'ACCEPTED');
    post('/api/owner/orders/{orderId}/ready', ownerPath + '/ready', tokens.owner, {},
      x => x.id === order.id && x.status === 'READY_FOR_DELIVERY');
    get('/api/courier/orders/available', '/api/courier/orders/available', tokens.courier,
      x => Array.isArray(x) && x.some(o => o.orderId === order.id));
    post('/api/courier/orders/{orderId}/delivery/accept', courierPath + '/accept', tokens.courier, {},
      x => x.orderId === order.id && x.courierId === f.courier.id && x.status === 'CLAIMED', 201);
    get('/api/courier/delivery/active', '/api/courier/delivery/active', tokens.courier,
      x => x.orderId === order.id && x.status === 'CLAIMED');
    post('/api/courier/orders/{orderId}/delivery/pickup', courierPath + '/pickup', tokens.courier, {},
      x => x.orderId === order.id && x.status === 'UNDER_DELIVERY');
    post('/api/courier/orders/{orderId}/delivery/delivered', courierPath + '/delivered', tokens.courier, {},
      x => x.orderId === order.id && x.status === 'DELIVERED' && x.earnedBonus === 0.96);
    get('/api/customer/orders/{orderId}', orderPath, tokens.customer,
      x => x.id === order.id && x.status === 'DELIVERED');
    get('/api/courier/delivery/active', '/api/courier/delivery/active', tokens.courier,
      x => x === null, 204);
    completed.add(1, {phase: phase()});
  } catch (_) {
    incomplete.add(1, {phase: phase()});
    if (mutationStarted) {
      laneQuarantined = true;
      quarantined.add(1, {phase: phase()});
    }
  }
}
