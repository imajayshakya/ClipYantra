// Shared k6 scenario profiles for ClipYantra load testing (LOD-001).
//
// These scenario definitions are imported by individual k6 test scripts
// (api_endpoints.js, concurrent_jobs.js, celery_worker.js, db_pool.js,
// ffmpeg_render.js, websocket_throughput.js).
//
// All thresholds are draft baselines — they must be validated on
// representative fixtures before production hardening sign-off.

export const scenarios = {
  // Ramp-up: gradually increase load to find breaking point.
  rampUp: {
    executor: 'ramping-vus',
    startVUs: 0,
    stages: [
      { duration: '30s', target: 10 },
      { duration: '30s', target: 25 },
      { duration: '30s', target: 50 },
    ],
    gracefulRampDown: '10s',
  },

  // Sustained: hold constant load to measure steady-state behavior.
  sustained: {
    executor: 'constant-vus',
    vus: 25,
    duration: '2m',
    gracefulStop: '10s',
  },

  // Spike: sudden burst of traffic to test resilience.
  spike: {
    executor: 'ramping-vus',
    startVUs: 0,
    stages: [
      { duration: '5s', target: 50 },
      { duration: '10s', target: 50 },
      { duration: '5s', target: 0 },
    ],
    gracefulRampDown: '5s',
  },

  // Soak: long-running load to detect leaks and degradation.
  soak: {
    executor: 'constant-vus',
    vus: 10,
    duration: '10m',
    gracefulStop: '10s',
  },
};

// Helper to pick a scenario by name, defaulting to sustained.
export function getScenario(name = 'sustained') {
  return scenarios[name] || scenarios.sustained;
}
