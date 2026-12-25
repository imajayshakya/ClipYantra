// MON-001 tests for AlertRules component

import React from 'react';
import { render, screen, waitFor, fireEvent } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ReactNode } from 'react';
import { AlertRules } from '@/components/monitoring/alert-rules';
import { useAlertRules, useCreateAlertRule, useDeleteAlertRule } from '@/hooks/useAlertRules';

jest.mock('@/hooks/useAlertRules', () => ({
  useAlertRules: jest.fn(),
  useCreateAlertRule: jest.fn(),
  useDeleteAlertRule: jest.fn(),
}));

const mockUseAlertRules = useAlertRules as jest.Mock;
const mockUseCreateAlertRule = useCreateAlertRule as jest.Mock;
const mockUseDeleteAlertRule = useDeleteAlertRule as jest.Mock;

const mockRules = [
  {
    id: 'rule-1',
    workspace_id: 'workspace-1',
    name: 'High error rate',
    description: 'Errors above 5%',
    metric: 'clipyantra_errors_total',
    condition: 'gt',
    threshold: 5,
    severity: 'critical',
    enabled: true,
    notification_channels: null,
    created_at: '2025-12-25T09:00:00Z',
    updated_at: '2025-12-25T09:00:00Z',
  },
  {
    id: 'rule-2',
    workspace_id: 'workspace-1',
    name: 'Queue backlog',
    description: null,
    metric: 'clipyantra_celery_queue_depth',
    condition: 'gt',
    threshold: 100,
    severity: 'warning',
    enabled: true,
    notification_channels: null,
    created_at: '2025-12-25T09:05:00Z',
    updated_at: '2025-12-25T09:05:00Z',
  },
];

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

describe('AlertRules', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('renders alert rules list', async () => {
    mockUseAlertRules.mockReturnValue({
      data: mockRules,
      isLoading: false,
      error: null,
    });
    mockUseCreateAlertRule.mockReturnValue({
      mutateAsync: jest.fn().mockResolvedValue(undefined),
      isPending: false,
      isError: false,
      error: null,
    });
    mockUseDeleteAlertRule.mockReturnValue({
      mutateAsync: jest.fn().mockResolvedValue(undefined),
      isPending: false,
    });

    render(<AlertRules />, { wrapper: createWrapper() });

    expect(screen.getByText('Alert Rules')).toBeInTheDocument();
    expect(screen.getByText('High error rate')).toBeInTheDocument();
    expect(screen.getByText('Queue backlog')).toBeInTheDocument();
    expect(screen.getByText('clipyantra_errors_total')).toBeInTheDocument();
    expect(screen.getByText('clipyantra_celery_queue_depth')).toBeInTheDocument();
    expect(screen.getAllByText('Enabled').length).toBeGreaterThan(0);
  });

  it('shows empty state when no rules', async () => {
    mockUseAlertRules.mockReturnValue({
      data: [],
      isLoading: false,
      error: null,
    });
    mockUseCreateAlertRule.mockReturnValue({
      mutateAsync: jest.fn().mockResolvedValue(undefined),
      isPending: false,
      isError: false,
      error: null,
    });
    mockUseDeleteAlertRule.mockReturnValue({
      mutateAsync: jest.fn().mockResolvedValue(undefined),
      isPending: false,
    });

    render(<AlertRules />, { wrapper: createWrapper() });

    expect(screen.getByText(/No alert rules configured/)).toBeInTheDocument();
  });

  it('shows loading state', () => {
    mockUseAlertRules.mockReturnValue({
      data: null,
      isLoading: true,
      error: null,
    });
    mockUseCreateAlertRule.mockReturnValue({
      mutateAsync: jest.fn().mockResolvedValue(undefined),
      isPending: false,
      isError: false,
      error: null,
    });
    mockUseDeleteAlertRule.mockReturnValue({
      mutateAsync: jest.fn().mockResolvedValue(undefined),
      isPending: false,
    });

    render(<AlertRules />, { wrapper: createWrapper() });

    expect(screen.getByText('Alert Rules')).toBeInTheDocument();
  });

  it('opens create form and submits', async () => {
    const mockMutateAsync = jest.fn().mockResolvedValue(undefined);
    mockUseAlertRules.mockReturnValue({
      data: [],
      isLoading: false,
      error: null,
    });
    mockUseCreateAlertRule.mockReturnValue({
      mutateAsync: mockMutateAsync,
      isPending: false,
      isError: false,
      error: null,
    });
    mockUseDeleteAlertRule.mockReturnValue({
      mutateAsync: jest.fn().mockResolvedValue(undefined),
      isPending: false,
    });

    render(<AlertRules />, { wrapper: createWrapper() });

    fireEvent.click(screen.getByText('Add Rule'));

    // Fill out the form
    fireEvent.change(screen.getByPlaceholderText('e.g. High error rate'), {
      target: { value: 'Test rule' },
    });
    fireEvent.change(screen.getByPlaceholderText('e.g. clipyantra_errors_total'), {
      target: { value: 'clipyantra_test_metric' },
    });
    fireEvent.change(screen.getByPlaceholderText('gt, lt, eq'), {
      target: { value: 'gt' },
    });
    fireEvent.change(screen.getByPlaceholderText('warning, critical'), {
      target: { value: 'warning' },
    });

    // Enter threshold (number input)
    const thresholdInputs = screen.getAllByRole('spinbutton') as HTMLInputElement[];
    fireEvent.change(thresholdInputs[0]!, { target: { value: '50' } });

    fireEvent.click(screen.getByText('Create Rule'));

    await waitFor(() => {
      expect(mockMutateAsync).toHaveBeenCalledWith(
        expect.objectContaining({
          name: 'Test rule',
          metric: 'clipyantra_test_metric',
          threshold: 50,
        })
      );
    });
  });
});
