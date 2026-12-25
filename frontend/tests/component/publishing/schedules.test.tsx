// PUB-003 tests for Schedules component

import { render, screen, fireEvent, waitFor, act } from '@testing-library/react';
import { Schedules } from '@/components/publishing/schedules';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ReactNode } from 'react';

// Mock the hooks
jest.mock('@/hooks/usePublishing', () => ({
  useSchedules: jest.fn(),
  useCreateSchedule: jest.fn(),
  useUpdateSchedule: jest.fn(),
  useDeleteSchedule: jest.fn(),
}));

import {
  useSchedules,
  useCreateSchedule,
  useUpdateSchedule,
  useDeleteSchedule,
} from '@/hooks/usePublishing';

const mockAccounts = [
  { id: 'account-1', username: 'testuser_ig', platform: 'instagram' },
  { id: 'account-2', username: 'testuser_yt', platform: 'youtube' },
];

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

const mockScheduleList = {
  items: [mockSchedule],
  total: 1,
  page: 1,
  page_size: 20,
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

describe('Schedules', () => {
  let mockUseSchedules: any;
  let mockUseCreateSchedule: any;
  let mockUseUpdateSchedule: any;
  let mockUseDeleteSchedule: any;

  beforeEach(() => {
    mockUseSchedules = {
      data: mockScheduleList,
      isLoading: false,
      error: null,
      refetch: jest.fn(),
    };
    mockUseCreateSchedule = {
      mutateAsync: jest.fn().mockResolvedValue(mockSchedule),
      isPending: false,
      isError: false,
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

    (useSchedules as jest.Mock).mockReturnValue(mockUseSchedules);
    (useCreateSchedule as jest.Mock).mockReturnValue(mockUseCreateSchedule);
    (useUpdateSchedule as jest.Mock).mockReturnValue(mockUseUpdateSchedule);
    (useDeleteSchedule as jest.Mock).mockReturnValue(mockUseDeleteSchedule);
  });

  afterEach(() => {
    jest.clearAllMocks();
  });

  it('renders schedules heading', () => {
    render(<Schedules accounts={mockAccounts} />, { wrapper: createWrapper() });

    expect(screen.getByRole('heading', { name: 'Publishing Schedules' })).toBeInTheDocument();
  });

  it('shows schedule list items', () => {
    render(<Schedules accounts={mockAccounts} />, { wrapper: createWrapper() });

    const accountText = screen.getAllByText('testuser_ig (instagram)');
    expect(accountText.length).toBeGreaterThan(0);
    expect(screen.getByText(/Category: reels • Cron: 0 9 \* \* \*/)).toBeInTheDocument();
    expect(screen.getByText(/Active/i)).toBeInTheDocument();
  });

  it('shows empty state when no schedules', () => {
    mockUseSchedules.data = {
      items: [],
      total: 0,
      page: 1,
      page_size: 20,
      total_pages: 0,
      has_next: false,
      has_prev: false,
    };

    render(<Schedules accounts={mockAccounts} />, { wrapper: createWrapper() });

    expect(screen.getByText(/No publishing schedules configured/i)).toBeInTheDocument();
  });

  it('shows loading state', () => {
    mockUseSchedules.isLoading = true;
    mockUseSchedules.data = null;

    render(<Schedules accounts={mockAccounts} />, { wrapper: createWrapper() });

    expect(screen.getByText(/Loading schedules/i)).toBeInTheDocument();
  });

  it('shows error state when API fails', () => {
    mockUseSchedules.error = new Error('Failed to load');
    mockUseSchedules.isLoading = false;
    mockUseSchedules.data = null;

    render(<Schedules accounts={mockAccounts} />, { wrapper: createWrapper() });

    expect(screen.getByText(/Failed to load schedules/i)).toBeInTheDocument();
  });

  it('opens create schedule dialog when Create Schedule clicked', () => {
    render(<Schedules accounts={mockAccounts} />, { wrapper: createWrapper() });

    const createButtons = screen.getAllByRole('button', { name: /Create Schedule/i });
    fireEvent.click(createButtons[0]!);

    expect(screen.getByLabelText(/Social Account/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/Category/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/Cron Expression/i)).toBeInTheDocument();
  });

  it('creates a schedule with valid data', async () => {
    render(<Schedules accounts={mockAccounts} />, { wrapper: createWrapper() });

    const createButtons = screen.getAllByRole('button', { name: /Create Schedule/i });
    fireEvent.click(createButtons[0]!);

    const accountSelect = screen.getByLabelText(/Social Account/i)! as HTMLSelectElement;
    fireEvent.change(accountSelect, { target: { value: 'account-1' } });

    const cronInput = screen.getByPlaceholderText(/0 9 \* \* \*/)! as HTMLInputElement;
    fireEvent.change(cronInput, { target: { value: '0 10 * * *' } });

    const dialogButtons = screen.getAllByRole('button', { name: /Create Schedule/i });
    fireEvent.click(dialogButtons[1]!);

    await waitFor(() => {
      expect(mockUseCreateSchedule.mutateAsync).toHaveBeenCalledWith({
        social_account_id: 'account-1',
        category: 'reels',
        metadata: null,
        cron_expression: '0 10 * * *',
        recurrence_count: null,
        next_run_at: null,
        state: 'active',
      });
    });
  });

  it('pauses a schedule when pause button clicked', async () => {
    render(<Schedules accounts={mockAccounts} />, { wrapper: createWrapper() });

    const pauseButton = screen.getAllByRole('button', { name: /Pause schedule/i })[0]!;
    fireEvent.click(pauseButton);

    await waitFor(() => {
      expect(mockUseUpdateSchedule.mutateAsync).toHaveBeenCalledWith({
        id: 'schedule-1',
        data: { state: 'paused' },
      });
    });
  });

  it('cancels a schedule when cancel button clicked', async () => {
    const originalConfirm = window.confirm;
    window.confirm = jest.fn(() => true);

    render(<Schedules accounts={mockAccounts} />, { wrapper: createWrapper() });

    const cancelButton = screen.getAllByRole('button', { name: /Cancel schedule/i })[0]!;
    fireEvent.click(cancelButton);

    await waitFor(() => {
      expect(mockUseDeleteSchedule.mutateAsync).toHaveBeenCalledWith('schedule-1');
    });

    window.confirm = originalConfirm;
  });

  it('does not cancel when user declines confirmation', async () => {
    const originalConfirm = window.confirm;
    window.confirm = jest.fn(() => false);

    render(<Schedules accounts={mockAccounts} />, { wrapper: createWrapper() });

    const cancelButton = screen.getAllByRole('button', { name: /Cancel schedule/i })[0]!;
    fireEvent.click(cancelButton);

    await waitFor(() => {
      expect(mockUseDeleteSchedule.mutateAsync).not.toHaveBeenCalled();
    });

    window.confirm = originalConfirm;
  });

  it('refetches schedules after create', async () => {
    render(<Schedules accounts={mockAccounts} />, { wrapper: createWrapper() });

    const createButtons = screen.getAllByRole('button', { name: /Create Schedule/i });
    fireEvent.click(createButtons[0]!);

    const accountSelect = screen.getByLabelText(/Social Account/i)! as HTMLSelectElement;
    fireEvent.change(accountSelect, { target: { value: 'account-1' } });

    const dialogButtons = screen.getAllByRole('button', { name: /Create Schedule/i });
    fireEvent.click(dialogButtons[1]!);

    await waitFor(() => {
      expect(mockUseSchedules.refetch).toHaveBeenCalled();
    });
  });
});

export default Schedules;
