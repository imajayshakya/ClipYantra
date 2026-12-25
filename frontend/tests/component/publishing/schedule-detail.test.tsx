// PUB-003 tests for ScheduleDetail component

import { render, screen, fireEvent, waitFor, act } from '@testing-library/react';
import { ScheduleDetail } from '@/components/publishing/schedule-detail';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ReactNode } from 'react';

// Mock the hooks
jest.mock('@/hooks/usePublishing', () => ({
  useSchedule: jest.fn(),
  useUpdateSchedule: jest.fn(),
  useDeleteSchedule: jest.fn(),
}));

import { useSchedule, useUpdateSchedule, useDeleteSchedule } from '@/hooks/usePublishing';

const mockSchedule = {
  id: 'schedule-1',
  workspace_id: 'workspace-1',
  clip_version_id: null,
  social_account_id: 'account-1',
  category: 'reels',
  metadata: null,
  cron_expression: '0 9 * * *',
  recurrence_count: null,
  next_run_at: '2025-12-25T09:00:00Z',
  state: 'active',
  created_at: '2024-01-01T00:00:00Z',
  updated_at: '2024-01-01T00:00:00Z',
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

describe('ScheduleDetail', () => {
  let mockUseSchedule: any;
  let mockUseUpdateSchedule: any;
  let mockUseDeleteSchedule: any;

  beforeEach(() => {
    mockUseSchedule = {
      data: mockSchedule,
      isLoading: false,
      error: null,
      refetch: jest.fn(),
    };
    mockUseUpdateSchedule = {
      mutateAsync: jest.fn().mockResolvedValue({ ...mockSchedule, state: 'paused' }),
      isPending: false,
      isError: false,
    };
    mockUseDeleteSchedule = {
      mutateAsync: jest.fn().mockResolvedValue({}),
      isPending: false,
      isError: false,
    };

    (useSchedule as jest.Mock).mockReturnValue(mockUseSchedule);
    (useUpdateSchedule as jest.Mock).mockReturnValue(mockUseUpdateSchedule);
    (useDeleteSchedule as jest.Mock).mockReturnValue(mockUseDeleteSchedule);
  });

  afterEach(() => {
    jest.clearAllMocks();
  });

  it('renders schedule details', () => {
    render(<ScheduleDetail scheduleId="schedule-1" />, { wrapper: createWrapper() });

    expect(screen.getByRole('heading', { name: 'Schedule Details' })).toBeInTheDocument();
    expect(screen.getByText('reels')).toBeInTheDocument();
    expect(screen.getByText('0 9 * * *')).toBeInTheDocument();
    expect(screen.getByText(/Active/i)).toBeInTheDocument();
  });

  it('shows loading state', () => {
    mockUseSchedule.isLoading = true;
    mockUseSchedule.data = null;

    render(<ScheduleDetail scheduleId="schedule-1" />, { wrapper: createWrapper() });

    expect(screen.getByText(/Loading schedule/i)).toBeInTheDocument();
  });

  it('shows error state when API fails', () => {
    mockUseSchedule.error = new Error('Failed to load');
    mockUseSchedule.isLoading = false;
    mockUseSchedule.data = null;

    render(<ScheduleDetail scheduleId="schedule-1" />, { wrapper: createWrapper() });

    expect(screen.getByText(/Schedule not found/i)).toBeInTheDocument();
  });

  it('shows back to schedules link when no schedule found', () => {
    mockUseSchedule.error = null;
    mockUseSchedule.isLoading = false;
    mockUseSchedule.data = null;

    render(<ScheduleDetail scheduleId="nonexistent" onBack={() => {}} />, {
      wrapper: createWrapper(),
    });

    expect(screen.getByText(/Back/)).toBeInTheDocument();
  });

  it('pauses a schedule when pause button clicked', async () => {
    render(<ScheduleDetail scheduleId="schedule-1" />, { wrapper: createWrapper() });

    const pauseButton = screen.getByRole('button', { name: /Pause schedule/i });
    expect(pauseButton).toBeInTheDocument();

    fireEvent.click(pauseButton);

    await waitFor(() => {
      expect(mockUseUpdateSchedule.mutateAsync).toHaveBeenCalledWith({
        id: 'schedule-1',
        data: { state: 'paused' },
      });
    });
  });

  it('resumes a paused schedule when play button clicked', async () => {
    mockUseSchedule.data = { ...mockSchedule, state: 'paused' };

    render(<ScheduleDetail scheduleId="schedule-1" />, { wrapper: createWrapper() });

    const resumeButton = screen.getByRole('button', { name: /Resume schedule/i });
    expect(resumeButton).toBeInTheDocument();

    fireEvent.click(resumeButton);

    await waitFor(() => {
      expect(mockUseUpdateSchedule.mutateAsync).toHaveBeenCalledWith({
        id: 'schedule-1',
        data: { state: 'active' },
      });
    });
  });

  it('cancels a schedule when cancel button clicked', async () => {
    const originalConfirm = window.confirm;
    window.confirm = jest.fn(() => true);

    render(<ScheduleDetail scheduleId="schedule-1" />, { wrapper: createWrapper() });

    const cancelButton = screen.getByRole('button', { name: /Cancel schedule/i });
    fireEvent.click(cancelButton);

    await waitFor(() => {
      expect(mockUseDeleteSchedule.mutateAsync).toHaveBeenCalledWith('schedule-1');
    });

    window.confirm = originalConfirm;
  });

  it('does not cancel when user declines confirmation', async () => {
    const originalConfirm = window.confirm;
    window.confirm = jest.fn(() => false);

    render(<ScheduleDetail scheduleId="schedule-1" />, { wrapper: createWrapper() });

    const cancelButton = screen.getByRole('button', { name: /Cancel schedule/i });
    fireEvent.click(cancelButton);

    await waitFor(() => {
      expect(mockUseDeleteSchedule.mutateAsync).not.toHaveBeenCalled();
    });

    window.confirm = originalConfirm;
  });

  it('opens edit form when Edit Schedule clicked', () => {
    render(<ScheduleDetail scheduleId="schedule-1" />, { wrapper: createWrapper() });

    fireEvent.click(screen.getByRole('button', { name: /Edit Schedule/i }));

    expect(screen.getByLabelText(/Cron Expression/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/Next Run At/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/State/i)).toBeInTheDocument();
  });

  it('saves schedule changes when Save clicked', async () => {
    render(<ScheduleDetail scheduleId="schedule-1" />, { wrapper: createWrapper() });

    fireEvent.click(screen.getByRole('button', { name: /Edit Schedule/i }));

    const cronInput = screen.getByLabelText(/Cron Expression/i) as HTMLInputElement;
    fireEvent.change(cronInput, { target: { value: '0 10 * * *' } });

    fireEvent.click(screen.getByRole('button', { name: /Save Changes/i }));

    await waitFor(() => {
      expect(mockUseUpdateSchedule.mutateAsync).toHaveBeenCalledWith({
        id: 'schedule-1',
        data: {
          cron_expression: '0 10 * * *',
          next_run_at: '2025-12-25T09:00:00Z',
          state: 'active',
          category: 'reels',
          social_account_id: 'account-1',
          clip_version_id: null,
          metadata: null,
        },
      });
    });
  });

  it('refetches schedule after update', async () => {
    render(<ScheduleDetail scheduleId="schedule-1" />, { wrapper: createWrapper() });

    const pauseButton = screen.getByRole('button', { name: /Pause schedule/i });
    fireEvent.click(pauseButton);

    await waitFor(() => {
      expect(mockUseSchedule.refetch).toHaveBeenCalled();
    });
  });
});

export default ScheduleDetail;
