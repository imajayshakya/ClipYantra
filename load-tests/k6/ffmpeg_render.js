// LOD-001 AC-LOD-001-005: FFmpeg render concurrency load test.
//
// Verifies N concurrent renders complete within resource limits without OOM
// or queue starvation.
//
// Runs against a dedicated load-test workspace; no production data or real
// user credentials. Uses synthetic test fixtures only.

import http from 'k6/http';
import { check, sleep } from 'k6';
import { Rate, Trend, Counter } from 'k6/metrics';
import { scenarios, getScenario } from './scenarios.js';

const errorRate = new Rate('errors');
const renderSubmitLatency = new Trend('render_submit_latency_ms');
const renderCompleteLatency = new Trend('render_complete_latency_ms');
const rendersCompleted = new Counter('renders_completed');
const rendersFailed = new Counter('renders_failed');
const oomEvents = new Counter('oom_events');

export const options = {
  scenarios: {
    ffmpeg_render: getScenario(__ENV.K6_SCENARIO || 'rampUp'),
  },
  thresholds: {
    errors: ['rate < 0.01'],
    'renders_completed': ['count > 0'],
    'oom_events': ['count == 0'],
    'render_submit_latency_ms': ['p(95) < 2000'],
    'render_complete_latency_ms': ['p(95) < 120000'],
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

// Number of concurrent renders (AC-LOD-001-005: N concurrent renders)
const CONCURRENT_RENDERS = __ENV.CONCURRENT_RENDERS || 10;
const SLA_SECONDS = __ENV.RENDER_SLA_SECONDS || 120;

let draftIds = [];

export function setup() {
  // Seed drafts with source_video_id so render jobs can be created.
  const created = [];
  for (let i = 0; i < 5; i++) {
    const res = http.post(`${API_V1}/drafts`, JSON.stringify({
      title: `synthetic-render-draft-${i}`,
      status: 'editing',
      version: 1,
      source_video_id: '00000000-0000-0000-0000-000000000099',
      timeline: { tracks: [] },
    }), { headers });
    if (res.status === 200 || res.status === 201) {
      try {
        const body = res.json();
        if (body.id) created.push(body.id);
      } catch (_) {}
    }
  }
  return { draftIds: created };
}

export default function (data) {
  const { draftIds } = data;
  const draftId = draftIds[__VU % draftIds.length] || '00000000-0000-0000-0000-000000000000';

  const start = Date.now();
  const res = http.post(`${API_V1}/drafts/${draftId}/render`, JSON.stringify({
    variant: '9:16',
    output_dir: '/renders/load-test',
  }), { headers });
  const submitLatency = Date.now() - start;
  renderSubmitLatency.add(submitLatency);

  const submitted = check(res, {
    'render submit status is 202': (r) => r.status === 202,
    'render submit latency <= 2000ms': (r) => submitLatency <= 2000,
  });

  errorRate.add(!submitted);

  if (submitted) {
    try {
      const body = res.json();
      const renderId = body.id || body.render_id;
      if (renderId) {
        // Poll render status until completion or SLA exceeded
        const deadline = Date.now() + SLA_SECONDS * 1000;
        let completed = false;
        while (Date.now() < deadline) {
          sleep(1);
          const statusRes = http.get(`${API_V1}/drafts/renders/${renderId}`, { headers });
          if (statusRes.status === 200) {
            try {
              const statusBody = statusRes.json();
              if (statusBody.status === 'completed') {
                completed = true;
                break;
              } else if (statusBody.status === 'failed') {
                break;
              } else if (statusBody.status === 'oom') {
                oomEvents.add(1);
                break;
              }
            } catch (_) {}
          }
        }
        if (completed) {
          const completeLatency = Date.now() - start;
          renderCompleteLatency.add(completeLatency);
          rendersCompleted.add(1);
          check(null, {
            'render completed within SLA': (v) => completeLatency <= SLA_SECONDS * 1000,
          });
        } else {
          rendersFailed.add(1);
          errorRate.add(1);
        }
      }
    } catch (_) {
      rendersFailed.add(1);
      errorRate.add(1);
    }
  }

  sleep(0.5);
}

export function teardown(data) {
  // No persistent data; load-test workspace is ephemeral.
}

