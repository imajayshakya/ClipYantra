// SEC-001 tests for SecurityAuditLog component

import React from 'react';
import { render, screen, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ReactNode } from 'react';
import { SecurityAuditLog } from '@/components/security/audit-log';
import { useSecurityAudit } from '@/hooks/useSecurityAudit';

jest.mock('@/hooks/useSecurityAudit', () => ({
  useSecurityAudit: jest.fn(),
}));

const mockUseSecurityAudit = useSecurityAudit as jest.Mock;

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
    {
      id: 'audit-2',
      workspace_id: 'workspace-1',
      actor_user_id: null,
      event_type: 'rate_limit_hit',
      severity: 'error',
      ip_address: '10.0.0.5',
      user_agent: null,
      endpoint: '/api/v1/clips',
      details: { path: '/api/v1/clips', limit: 100 },
      created_at: '2025-12-25T09:05:00Z',
    },
  ],
  total: 2,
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

describe('SecurityAuditLog', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('renders audit entries table', async () => {
    mockUseSecurityAudit.mockReturnValue({
      data: mockAuditList,
      isLoading: false,
      error: null,
      isFetching: false,
    });

    render(<SecurityAuditLog />, { wrapper: createWrapper() });

    await waitFor(() => {
      expect(screen.getByText('Security Audit Log')).toBeInTheDocument();
    });

    expect(screen.getByText('Authentication Failure')).toBeInTheDocument();
    expect(screen.getByText('Rate Limit Hit')).toBeInTheDocument();
    expect(screen.getAllByText('workspace-1')).toHaveLength(2);
    expect(screen.getByText('192.168.1.1')).toBeInTheDocument();
    expect(screen.getByText('10.0.0.5')).toBeInTheDocument();
    expect(screen.getByText('/api/v1/auth/login')).toBeInTheDocument();
    expect(screen.getByText('/api/v1/clips')).toBeInTheDocument();
  });

  it('shows loading state', () => {
    mockUseSecurityAudit.mockReturnValue({
      data: null,
      isLoading: true,
      error: null,
      isFetching: false,
    });

    render(<SecurityAuditLog />, { wrapper: createWrapper() });

    expect(screen.getByText('Security Audit Log')).toBeInTheDocument();
    expect(screen.getByText(/Loading audit entries/)).toBeInTheDocument();
  });

  it('shows error state', () => {
    mockUseSecurityAudit.mockReturnValue({
      data: null,
      isLoading: false,
      error: new Error('Failed to load'),
      isFetching: false,
    });

    render(<SecurityAuditLog />, { wrapper: createWrapper() });

    expect(screen.getByText(/Failed to load audit entries/)).toBeInTheDocument();
  });

  it('shows empty state when no entries', async () => {
    mockUseSecurityAudit.mockReturnValue({
      data: {
        items: [],
        total: 0,
        page: 1,
        page_size: 50,
        total_pages: 0,
        has_next: false,
        has_prev: false,
      },
      isLoading: false,
      error: null,
      isFetching: false,
    });

    render(<SecurityAuditLog />, { wrapper: createWrapper() });

    await waitFor(() => {
      expect(screen.getByText(/No audit entries found/)).toBeInTheDocument();
    });
  });

  it('renders severity badges', async () => {
    mockUseSecurityAudit.mockReturnValue({
      data: mockAuditList,
      isLoading: false,
      error: null,
      isFetching: false,
    });

    render(<SecurityAuditLog />, { wrapper: createWrapper() });

    await waitFor(() => {
      expect(screen.getByText('warning')).toBeInTheDocument();
      expect(screen.getByText('error')).toBeInTheDocument();
    });
  });
});
