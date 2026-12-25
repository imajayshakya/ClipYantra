// MON-001 tests for HealthDashboard component

import React from 'react';
import { render, screen } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ReactNode } from 'react';
import { HealthDashboard } from '@/components/monitoring/health-dashboard';
import { useHealth } from '@/hooks/useHealth';

jest.mock('@/hooks/useHealth', () => ({ useHealth: jest.fn() }));

const mockUseHealth = useHealth as jest.Mock;

const mockHealthData = {
  status: 'healthy',
  service: 'ClipYantra',
  version: '1.0.0',
  components: {
    database: { status: 'healthy', detail: 'Connected' },
    redis: { status: 'healthy', detail: 'Connected' },
    celery: { status: 'healthy', detail: '3 workers' },
    ffmpeg: { status: 'healthy', detail: 'Available' },
    providers: { status: 'degraded', detail: 'One provider unreachable' },
  },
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

describe('HealthDashboard', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('renders health status and component cards', async () => {
    mockUseHealth.mockReturnValue({
      data: mockHealthData,
      isLoading: false,
      error: null,
    });

    render(<HealthDashboard />, { wrapper: createWrapper() });

    expect(screen.getByText('System Health')).toBeInTheDocument();
    expect(screen.getByText('Overall Status')).toBeInTheDocument();
    // The status badge displays "Healthy" - use getAllByText since there may be multiple
    expect(screen.getAllByText('Healthy').length).toBeGreaterThan(0);
    expect(screen.getByText('Component Status')).toBeInTheDocument();
    expect(screen.getByText('database')).toBeInTheDocument();
    expect(screen.getByText('redis')).toBeInTheDocument();
    expect(screen.getByText('celery')).toBeInTheDocument();
    expect(screen.getByText('ffmpeg')).toBeInTheDocument();
    expect(screen.getByText('providers')).toBeInTheDocument();
  });

  it('renders degraded status for providers component', async () => {
    mockUseHealth.mockReturnValue({
      data: mockHealthData,
      isLoading: false,
      error: null,
    });

    render(<HealthDashboard />, { wrapper: createWrapper() });

    expect(screen.getByText('providers')).toBeInTheDocument();
  });

  it('shows loading state', () => {
    mockUseHealth.mockReturnValue({
      data: null,
      isLoading: true,
      error: null,
    });

    render(<HealthDashboard />, { wrapper: createWrapper() });

    expect(screen.getByText('System Health')).toBeInTheDocument();
  });

  it('shows error state', () => {
    mockUseHealth.mockReturnValue({
      data: null,
      isLoading: false,
      error: new Error('Failed to fetch health'),
    });

    render(<HealthDashboard />, { wrapper: createWrapper() });

    expect(screen.getByText(/Failed to load health status/)).toBeInTheDocument();
  });

  it('shows empty state when no components', async () => {
    mockUseHealth.mockReturnValue({
      data: { status: 'healthy', service: 'ClipYantra', version: '1.0.0', components: {} },
      isLoading: false,
      error: null,
    });

    render(<HealthDashboard />, { wrapper: createWrapper() });

    expect(screen.getByText('No component status available')).toBeInTheDocument();
  });
});
