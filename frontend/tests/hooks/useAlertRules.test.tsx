// MON-001 tests for useAlertRules hooks

import { renderHook, act, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ReactNode } from 'react';
import {
  useAlertRules,
  useCreateAlertRule,
  useUpdateAlertRule,
  useDeleteAlertRule,
} from '@/hooks/useAlertRules';

import { api } from '@/lib/api';

jest.mock('@/lib/api', () => ({
  api: { get: jest.fn(), post: jest.fn(), put: jest.fn(), delete: jest.fn() },
}));

const mockGet = api.get as jest.Mock;
const mockPost = api.post as jest.Mock;
const mockPut = api.put as jest.Mock;
const mockDelete = api.delete as jest.Mock;

const createWrapper = () => {
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: { retry: false },
      mutations: { retry: false },
    },
  });

  function Wrapper({ children }: { children: ReactNode }) {
    return <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>;
  }
  return Wrapper;
};

const mockRules = [
  {
    id: 'rule-1',
    workspace_id: 'workspace-1',
    name: 'High error rate',
    metric: 'clipyantra_errors_total',
    condition: 'gt',
    threshold: 5,
    severity: 'critical',
    enabled: true,
  },
];

describe('useAlertRules', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('fetches alert rules successfully', async () => {
    mockGet.mockResolvedValue(mockRules);

    const { result } = renderHook(() => useAlertRules(), {
      wrapper: createWrapper(),
    });

    await waitFor(() => expect(result.current.isSuccess).toBe(true));

    expect(mockGet).toHaveBeenCalledWith('/api/v1/monitoring/alert-rules');
    expect(result.current.data).toEqual(mockRules);
    expect(result.current.isLoading).toBe(false);
    expect(result.current.error).toBeNull();
  });

  it('returns error when fetch fails', async () => {
    mockGet.mockRejectedValue(new Error('Rules unavailable'));

    const { result } = renderHook(() => useAlertRules(), {
      wrapper: createWrapper(),
    });

    await waitFor(() => expect(result.current.isError).toBe(true));
  });

  it('creates an alert rule', async () => {
    const newRule = {
      name: 'Queue backlog',
      metric: 'clipyantra_celery_queue_depth',
      condition: 'gt',
      threshold: 100,
      severity: 'warning',
      enabled: true,
    };
    mockPost.mockResolvedValue({ data: { ...newRule, id: 'rule-2' } });

    const { result } = renderHook(() => useCreateAlertRule(), {
      wrapper: createWrapper(),
    });

    await act(async () => {
      await result.current.mutateAsync(newRule);
    });

    expect(mockPost).toHaveBeenCalledWith('/api/v1/monitoring/alert-rules', newRule);
  });

  it('updates an alert rule', async () => {
    mockPut.mockResolvedValue({ data: { ...mockRules[0], enabled: false } });

    const { result } = renderHook(() => useUpdateAlertRule(), {
      wrapper: createWrapper(),
    });

    await act(async () => {
      await result.current.mutateAsync({ ruleId: 'rule-1', data: { enabled: false } });
    });

    expect(mockPut).toHaveBeenCalledWith('/api/v1/monitoring/alert-rules/rule-1', {
      enabled: false,
    });
  });

  it('deletes an alert rule', async () => {
    mockDelete.mockResolvedValue({ data: null });

    const { result } = renderHook(() => useDeleteAlertRule(), {
      wrapper: createWrapper(),
    });

    await act(async () => {
      await result.current.mutateAsync('rule-1');
    });

    expect(mockDelete).toHaveBeenCalledWith('/api/v1/monitoring/alert-rules/rule-1');
  });
});
