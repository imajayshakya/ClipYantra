// LOD-001 AC-LOD-001-004: Database connection pool load test.
//
// Verifies pool sizing under concurrent API load with no connection
// exhaustion errors.
//
// Runs against a dedicated load-test workspace; no production data or real
// user credentials. Uses synthetic test fixtures only.

import http from 'k6/http';
import { check, sleep } from 'k6';
import { Rate, Trend, Counter } from 'k6/metrics';
import { scenarios, getScenario } from './scenarios.js';

const errorRate = new Rate('errors');
const requestLatency = new Trend('api_request_latency_ms');
const poolExhaustionErrors = new Counter('pool_exhaustion_errors');
const requestsCompleted = new Counter('requests_completed');

export const options = {
  scenarios: {
    db_pool: getScenario(__ENV.K6_SCENARIO || 'rampUp'),
  },
  thresholds: {
    errors: ['rate < 0.01'],
    'pool_exhaustion_errors': ['count == 0'],
    'api_request_latency_ms': ['p(95) < 2000'],
  },
};

const BASE_URL = __ENV.BASE_URL || 'http://localhost:8000';
const API_V1 = `${BASE_URL}/api/v1`;

const LOAD_TEST_WORKSPACE_ID = '00000000-0000-0000-0000-000000000001';
const LOAD_TEST_USER_ID = '00000000-0000-0000-0000-000000000002';

const headers = {
  'Content-Type': 'application/json',
  'X-Workspace-ID': LOAD_TEST_WORKSPACE_ID,
};

// Mix of endpoints to exercise the DB connection pool under concurrent load.
const ENDPOINTS = [
  { method: 'GET', path: '/health' },
  { method: 'GET', path: '/metrics' },
  { method: 'GET', path: '/sources' },
  { method: 'GET', path: '/publishing/accounts' },
];

let sourceIds = [];

export function setup() {
  const created = [];
  for (let i = 0; i < 5; i++) {
    const res = http.post(`${API_V1}/sources`, JSON.stringify({
      filename: `synthetic-pool-${i}.mp4`,
      content_type: 'video/mp4',
      size_bytes: 1024 * 1024,
      duration_seconds: 60,
    }), { headers });
    if (res.status === 200 || res.status === 201) {
      try {
        const body = res.json();
        if (body.id) created.push(body.id);
      } catch (_) {}
    }
  }
  return { sourceIds: created };
}

export default function (data) {
  const { sourceIds } = data;
  const ep = ENDPOINTS[__VU % ENDPOINTS.length];

  let url;
  if (ep.path === '/sources' && sourceIds.length > 0) {
    url = `${API_V1}/sources/${sourceIds[__VU % sourceIds.length]}`;
  } else if (ep.path === '/publishing/accounts') {
    url = `${BASE_URL}${ep.path.replace('/api/v1', '')}`;
  } else {
    url = `${BASE_URL}${ep.path}`;
  }

  const start = Date.now();
  const res = http.request(ep.method, url, ep.method === 'POST' ? JSON.stringify({}) : null, { headers });
  const latency = Date.now() - start;
  requestLatency.add(latency);

  const ok = res.status === 200 || res.status === 201 || res.status === 202;
  errorRate.add(!ok);
  if (ok) requestsCompleted.add(1);

  // Detect connection exhaustion errors (503 with pool-related detail)
  if (res.status === 503) {
    try {
      const body = res.json();
      const detail = JSON.stringify(body);
      if (/pool|connection|exhaust|timeout/i.test(detail)) {
        poolExhaustionErrors.add(1);
      }
    } catch (_) {
      poolExhaustionErrors.add(1);
    }
  }

  check(res, {
    'request not a connection exhaustion error': (r) => r.status !== 503,
    'request latency <= 2000ms': (r) => latency <= 2000,
  });

  sleep(0.5);
}

export function teardown(data) {
  // No persistent data; load-test workspace is ephemeral.
}
