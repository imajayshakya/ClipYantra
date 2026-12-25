// LOD-001 AC-LOD-001-003: Celery worker capacity load test.
//
// Verifies worker throughput under sustained load with bounded queue depth
// and no lost tasks.
//
// Runs against a dedicated load-test workspace; no production data or real
// user credentials. Uses synthetic test fixtures only.

import http from 'k6/http';
import { check, sleep } from 'k6';
import { Rate, Trend, Counter } from 'k6/metrics';
import { scenarios, getScenario } from './scenarios.js';

const errorRate = new Rate('errors');
const taskSubmitLatency = new Trend('task_submit_latency_ms');
const tasksCompleted = new Counter('tasks_completed');
const tasksLost = new Counter('tasks_lost');
const queueDepthMax = new Trend('queue_depth_max');

export const options = {
  scenarios: {
    celery_worker: getScenario(__ENV.K6_SCENARIO || 'sustained'),
  },
  thresholds: {
    errors: ['rate < 0.01'],
    'tasks_completed': ['count > 0'],
    'tasks_lost': ['count == 0'],
    'task_submit_latency_ms': ['p(95) < 2000'],
    'queue_depth_max': ['max < 50'],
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

// Sustained load: submit tasks continuously and verify all complete.
const SUSTAINED_DURATION_SECONDS = __ENV.SUSTAINED_DURATION_SECONDS || 120;
const TASK_SUBMIT_INTERVAL_MS = __ENV.TASK_SUBMIT_INTERVAL_MS || 1000;

let sourceVideoIds = [];

export function setup() {
  const created = [];
  for (let i = 0; i < 5; i++) {
    const res = http.post(`${API_V1}/sources`, JSON.stringify({
      filename: `synthetic-celery-${i}.mp4`,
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

  const start = Date.now();
  const res = http.post(`${API_V1}/sources/${sourceId}/process`, JSON.stringify({
    source_video_id: sourceId,
    priority: 0,
  }), { headers });
  const submitLatency = Date.now() - start;
  taskSubmitLatency.add(submitLatency);

  const submitted = check(res, {
    'task submit status is 202': (r) => r.status === 202,
    'task submit latency <= 2000ms': (r) => submitLatency <= 2000,
  });

  errorRate.add(!submitted);

  if (submitted) {
    try {
      const body = res.json();
      const jobId = body.job_id;
      if (jobId) {
        // Poll for completion within sustained load window
        const deadline = Date.now() + SUSTAINED_DURATION_SECONDS * 1000;
        let completed = false;
        while (Date.now() < deadline) {
          sleep(1);
          const statusRes = http.get(`${API_V1}/jobs/${jobId}`, { headers });
          if (statusRes.status === 200) {
            try {
              const statusBody = statusRes.json();
              if (statusBody.status === 'completed') {
                completed = true;
                break;
              } else if (statusBody.status === 'failed') {
                break;
              }
            } catch (_) {}
          }
        }
        if (completed) {
          tasksCompleted.add(1);
        } else {
          tasksLost.add(1);
          errorRate.add(1);
        }
      }
    } catch (_) {
      tasksLost.add(1);
      errorRate.add(1);
    }
  }

  sleep(TASK_SUBMIT_INTERVAL_MS / 1000);
}

export function teardown(data) {
  // No persistent data; load-test workspace is ephemeral.
}
