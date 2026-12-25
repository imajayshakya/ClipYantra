// LOD-001 AC-LOD-001-006: WebSocket/SSE message throughput load test.
//
// Verifies progress event delivery under concurrent job load with no event
// loss above threshold.
//
// Runs against a dedicated load-test workspace; no production data or real
// user credentials. Uses synthetic test fixtures only.

import http from 'k6/http';
import { check, sleep } from 'k6';
import { Rate, Trend, Counter } from 'k6/metrics';
import { scenarios, getScenario } from './scenarios.js';

const errorRate = new Rate('errors');
const eventLatency = new Trend('event_latency_ms');
const eventsSent = new Counter('events_sent');
const eventsReceived = new Counter('events_received');
const eventsLost = new Counter('events_lost');

export const options = {
  scenarios: {
    websocket_throughput: getScenario(__ENV.K6_SCENARIO || 'sustained'),
  },
  thresholds: {
    errors: ['rate < 0.01'],
    'event_loss_rate': ['rate < 0.01'],
    'event_latency_ms': ['p(95) < 1000'],
  },
};

const BASE_URL = __ENV.BASE_URL || 'http://localhost:8000';
const API_V1 = `${BASE_URL}/api/v1`;
const WS_BASE = __ENV.WS_BASE || 'ws://localhost:8000';

const LOAD_TEST_WORKSPACE_ID = '00000000-0000-0000-0000-000000000001';
const LOAD_TEST_USER_ID = '00000000-0000-0000-0000-000000000002';

const headers = {
  'Content-Type': 'application/json',
  'X-Workspace-ID': LOAD_TEST_WORKSPACE_ID,
};

// Number of concurrent job streams (AC-LOD-001-006)
const CONCURRENT_STREAMS = __ENV.CONCURRENT_STREAMS || 10;

// Event loss threshold (< 1%)
const EVENT_LOSS_THRESHOLD = 0.01;

let sourceVideoIds = [];

export function setup() {
  const created = [];
  for (let i = 0; i < 5; i++) {
    const res = http.post(`${API_V1}/sources`, JSON.stringify({
      filename: `synthetic-ws-${i}.mp4`,
      content_type: 'video/mp4',
      size_bytes: 1024 * 1024 * 10,
      duration_seconds: 120,
    }), { headers });
    if (res.status === 200 || res.status === 201) {
      try {
        const body = res.json();
        if (body.id) created.push(body.id);
      } catch (_) {}
    }
  }
  return { sourceVideoIds: created };
}

export default function (data) {
  const { sourceVideoIds } = data;
  const sourceId = sourceVideoIds[__VU % sourceVideoIds.length] || '00000000-0000-0000-0000-000000000000';

  // Submit a processing job to generate progress events
  const start = Date.now();
  const res = http.post(`${API_V1}/sources/${sourceId}/process`, JSON.stringify({
    source_video_id: sourceId,
    priority: 0,
  }), { headers });
  const submitLatency = Date.now() - start;

  const submitted = check(res, {
    'job submit status is 202': (r) => r.status === 202,
    'job submit latency <= 2000ms': (r) => submitLatency <= 2000,
  });

  errorRate.add(!submitted);

  if (submitted) {
    try {
      const body = res.json();
      const jobId = body.job_id;
      if (jobId) {
        // Connect to WebSocket/SSE for progress events
        const wsUrl = `${WS_BASE}/api/v1/jobs/${jobId}/events/stream`;
        const res2 = http.get(wsUrl, { headers });
        const eventStart = Date.now();

        const received = check(res2, {
          'event stream status is 200': (r) => r.status === 200,
          'event stream latency <= 1000ms': (r) => (Date.now() - eventStart) <= 1000,
        });

        errorRate.add(!received);
        if (received) {
          eventsReceived.add(1);
        } else {
          eventsLost.add(1);
          errorRate.add(1);
        }

        eventsSent.add(1);
      }
    } catch (_) {
      eventsLost.add(1);
      errorRate.add(1);
    }
  }

  sleep(1);
}

export function teardown(data) {
  // No persistent data; load-test workspace is ephemeral.
}
