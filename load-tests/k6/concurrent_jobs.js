// LOD-001 AC-LOD-001-002: Concurrent job processing load test.
//
// Submits N simultaneous processing jobs and verifies all complete within SLA
// without worker exhaustion.
//
// Runs against a dedicated load-test workspace; no production data or real
// user credentials. Uses synthetic test fixtures only.

import http from 'k6/http';
import { check, sleep } from 'k6';
import { Rate, Trend, Counter } from 'k6/metrics';
import { scenarios, getScenario } from './scenarios.js';

const errorRate = new Rate('errors');
const jobSubmitLatency = new Trend('job_submit_latency_ms');
const jobCompleteLatency = new Trend('job_complete_latency_ms');
const jobsCompleted = new Counter('jobs_completed');
const jobsFailed = new Counter('jobs_failed');

export const options = {
  scenarios: {
    concurrent_jobs: getScenario(__ENV.K6_SCENARIO || 'rampUp'),
  },
  thresholds: {
    errors: ['rate < 0.01'],
    'jobs_completed': ['count > 0'],
    'job_submit_latency_ms': ['p(95) < 2000'],
    'job_complete_latency_ms': ['p(95) < 120000'],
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

// Number of concurrent jobs to submit (AC-LOD-001-002: N simultaneous jobs)
const CONCURRENT_JOB_COUNT = __ENV.CONCURRENT_JOB_COUNT || 20;
const SLA_SECONDS = __ENV.JOB_SLA_SECONDS || 120;

let sourceVideoIds = [];

export function setup() {
  // Seed source videos with completed transcripts so processing jobs can be created.
  const created = [];
  for (let i = 0; i < 5; i++) {
    const res = http.post(`${API_V1}/sources`, JSON.stringify({
      filename: `synthetic-job-${i}.mp4`,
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
  jobSubmitLatency.add(submitLatency);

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
        // Poll job status until completion or SLA exceeded
        const deadline = Date.now() + SLA_SECONDS * 1000;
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
          const completeLatency = Date.now() - start;
          jobCompleteLatency.add(completeLatency);
          jobsCompleted.add(1);
          check(null, {
            'job completed within SLA': (v) => completeLatency <= SLA_SECONDS * 1000,
          });
        } else {
          jobsFailed.add(1);
          errorRate.add(1);
        }
      }
    } catch (_) {
      jobsFailed.add(1);
      errorRate.add(1);
    }
  }

  sleep(0.5);
}

export function teardown(data) {
  // No persistent data; load-test workspace is ephemeral.
}
