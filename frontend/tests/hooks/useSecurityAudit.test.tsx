// SEC-001 tests for useSecurityAudit hook

import { renderHook, act, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ReactNode } from 'react';
import { api } from '@/lib/api';
import {
  useSecurityAudit,
  useCreateSecurityAuditLog,
  securityAuditKeys,
} from '@/hooks/useSecurityAudit';

jest.mock('@/lib/api', () => ({
  api: {
    get: jest.fn(),
    post: jest.fn(),
  },
}));

const mockGet = api.get as jest.Mock;
const mockPost = api.post as jest.Mock;

const mockAuditList = {
  items: [
    {
      id: 'audit-1',
      workspace_id: 'workspace-1',
      actor_user_id: 'user-1',
      event_type: 'auth_failure',
      severity: 'warning',
      ip_address: '192.168.1.1',
      user_agent: 'Mozilla/5.0',
      endpoint: '/api/v1/auth/login',
      details: { reason: 'invalid credentials' },
      created_at: '2025-12-25T09:00:00Z',
    },
  ],
  total: 1,
  page: 1,
  page_size: 50,
  total_pages: 1,
  has_next: false,
  has_prev: false,
};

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

describe('useSecurityAudit', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  describe('useSecurityAudit', () => {
    it('fetches audit logs list', async () => {
      mockGet.mockResolvedValue(mockAuditList);

      const { result } = renderHook(() => useSecurityAudit({ page_size: 50 }), {
        wrapper: createWrapper(),
      });

      expect(result.current.isLoading).toBe(true);

      await waitFor(() => {
        expect(result.current.data).toEqual(mockAuditList);
      });

      expect(mockGet).toHaveBeenCalledWith('/api/v1/security-audit/logs?page_size=50');
    });

    it('passes all filter params to api', async () => {
      mockGet.mockResolvedValue(mockAuditList);

      const { result } = renderHook(
        () => useSecurityAudit({ page: 2, page_size: 20, event_type: 'auth_failure', severity: 'warning' }),
        { wrapper: createWrapper() }
      );

      await waitFor(() => {
        expect(result.current.isSuccess).toBe(true);
      });

      expect(mockGet).toHaveBeenCalledWith(
        '/api/v1/security-audit/logs?page=2&page_size=20&event_type=auth_failure&severity=warning'
      );
    });

    it('returns empty items when no data', async () => {
      mockGet.mockResolvedValue({ items: [], total: 0, page: 1, page_size: 50, total_pages: 0, has_next: false, has_prev: false });

      const { result } = renderHook(() => useSecurityAudit(), {
        wrapper: createWrapper(),
      });

      await waitFor(() => {
        expect(result.current.data?.items).toEqual([]);
      });
    });

    it('returns isError on failure', async () => {
      mockGet.mockRejectedValue(new Error('Failed to fetch'));

      const { result } = renderHook(() => useSecurityAudit(), {
        wrapper: createWrapper(),
      });

      await waitFor(() => {
        expect(result.current.isError).toBe(true);
      });
    });
  });

  describe('useCreateSecurityAuditLog', () => {
    const newLog = {
      event_type: 'auth_failure',
      severity: 'warning',
      ip_address: '192.168.1.1',
      user_agent: 'Mozilla/5.0',
      endpoint: '/api/v1/auth/login',
      details: { reason: 'invalid credentials' },
    };

    const createdLog = {
      id: 'audit-2',
      workspace_id: 'workspace-1',
      actor_user_id: null,
      ...newLog,
      created_at: '2025-12-25T10:00:00Z',
    };

    it('creates a new audit log entry', async () => {
      mockPost.mockResolvedValue(createdLog);

      const { result } = renderHook(() => useCreateSecurityAuditLog(), {
        wrapper: createWrapper(),
      });

      await act(async () => {
        await result.current.mutateAsync(newLog);
      });

      expect(mockPost).toHaveBeenCalledWith('/api/v1/security-audit/logs', newLog);
      await waitFor(() => {
        expect(result.current.data).toEqual(createdLog);
      });
    });

    it('returns error on failure', async () => {
      mockPost.mockRejectedValue(new Error('Failed to create'));

      const { result } = renderHook(() => useCreateSecurityAuditLog(), {
        wrapper: createWrapper(),
      });

      await act(async () => {
        await result.current.mutateAsync(newLog).catch(() => {});
      });

      await waitFor(() => {
        expect(result.current.isError).toBe(true);
      });
    });
  });

  describe('securityAuditKeys', () => {
    it('exports stable query keys', () => {
      expect(securityAuditKeys.all).toEqual(['security-audit']);
      expect(securityAuditKeys.logs()).toEqual(['security-audit', 'logs']);
    });
  });
});
