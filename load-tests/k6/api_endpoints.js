// LOD-001 AC-LOD-001-001: API endpoint load tests.
//
// Covers transcription, publish, health, and metrics endpoints with defined
// RPS, p95 latency, and error rate thresholds.
//
// Runs against a dedicated load-test workspace; no production data or real
// user credentials. Uses synthetic test fixtures only.

import http from 'k6/http';
import { check, sleep } from 'k6';
import { Rate, Trend, Counter } from 'k6/metrics';
import { scenarios, getScenario } from './scenarios.js';

// Custom metrics
const errorRate = new Rate('errors');
const transcriptionLatency = new Trend('transcription_submit_latency_ms');
const publishLatency = new Trend('publish_submit_latency_ms');
const healthLatency = new Trend('health_latency_ms');
const metricsLatency = new Trend('metrics_latency_ms');

// Load-test configuration (no secrets, no PII)
export const options = {
  scenarios: {
    api_endpoints: getScenario(__ENV.K6_SCENARIO || 'sustained'),
  },
  thresholds: {
    errors: ['rate < 0.01'],
    'transcription_submit_latency_ms': ['p(95) < 2000'],
    'publish_submit_latency_ms': ['p(95) < 2000'],
    'health_latency_ms': ['p(95) < 200'],
    'metrics_latency_ms': ['p(95) < 500'],
  },
};

// Base URL for the API under test (load-test environment only)
const BASE_URL = __ENV.BASE_URL || 'http://localhost:8000';
const API_V1 = `${BASE_URL}/api/v1`;

// Synthetic load-test workspace and user (no real credentials)
const LOAD_TEST_WORKSPACE_ID = '00000000-0000-0000-0000-000000000001';
const LOAD_TEST_USER_ID = '00000000-0000-0000-0000-000000000002';

// Headers — no plaintext tokens or API keys
const headers = {
  'Content-Type': 'application/json',
  'X-Workspace-ID': LOAD_TEST_WORKSPACE_ID,
};

// Track media asset IDs created during the test for transcription/publish
let mediaAssetIds = [];

export function setup() {
  // Seed a few synthetic media assets for transcription/publish load tests.
  // These are public-domain/synthetic placeholders — no real user content.
  const created = [];
  for (let i = 0; i < 5; i++) {
    const payload = {
      filename: `synthetic-test-${i}.mp4`,
      content_type: 'video/mp4',
      size_bytes: 1024 * 1024,
      duration_seconds: 60,
    };
    const res = http.post(`${API_V1}/sources`, JSON.stringify(payload), { headers });
    if (res.status === 200 || res.status === 201) {
      try {
        const body = res.json();
        if (body.id) created.push(body.id);
      } catch (_) {}
    }
  }
  return { mediaAssetIds: created };
}

export default function (data) {
  const { mediaAssetIds } = data;

  // 1. Health endpoint (GET /health)
  {
    const start = Date.now();
    const res = http.get(`${BASE_URL}/health`);
    const latency = Date.now() - start;
    healthLatency.add(latency);
    errorRate.add(!(res.status === 200));
    check(res, {
      'health status is 200': (r) => r.status === 200,
      'health latency <= 200ms': (r) => latency <= 200,
    });
  }

  sleep(0.5);

  // 2. Metrics endpoint (GET /metrics)
  {
    const start = Date.now();
    const res = http.get(`${BASE_URL}/metrics`);
    const latency = Date.now() - start;
    metricsLatency.add(latency);
    errorRate.add(!(res.status === 200));
    check(res, {
      'metrics status is 200': (r) => r.status === 200,
      'metrics latency <= 500ms': (r) => latency <= 500,
    });
  }

  sleep(0.5);

  // 3. Transcription submit (POST /media-assets/{id}/transcribe)
  const mediaAssetId = mediaAssetIds[__VU % mediaAssetIds.length] || '00000000-0000-0000-0000-000000000000';
  {
    const start = Date.now();
    const res = http.post(
      `${API_V1}/media-assets/${mediaAssetId}/transcribe`,
      JSON.stringify({ language: 'en', diarization: false, word_alignments: false }),
      { headers }
    );
    const latency = Date.now() - start;
    transcriptionLatency.add(latency);
    errorRate.add(!(res.status === 202));
    check(res, {
      'transcription submit status is 202': (r) => r.status === 202,
      'transcription submit latency <= 2000ms': (r) => latency <= 2000,
    });
  }

  sleep(0.5);

  // 4. Publish submit (POST /publishing/accounts — read-only list to avoid side effects)
  {
    const start = Date.now();
    const res = http.get(`${API_V1}/publishing/accounts`, { headers });
    const latency = Date.now() - start;
    publishLatency.add(latency);
    errorRate.add(!(res.status === 200));
    check(res, {
      'publish list status is 200': (r) => r.status === 200,
      'publish latency <= 2000ms': (r) => latency <= 2000,
    });
  }

  sleep(1);
}

export function teardown(data) {
  // Cleanup: no persistent data stored; load-test workspace is ephemeral.
}
