// PUB-002 tests for Schedule component

import { render, screen, fireEvent, waitFor, act } from '@testing-library/react';
import { Schedule } from '@/components/publishing/schedule';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ReactNode } from 'react';

// Mock the hooks
jest.mock('@/hooks/usePublishing', () => ({
  useSchedulePost: jest.fn(),
  useScheduledPosts: jest.fn(),
}));

import { useSchedulePost, useScheduledPosts } from '@/hooks/usePublishing';

import { SocialAccount } from '@/hooks/usePublishing';

const mockAccounts: SocialAccount[] = [
  {
    id: 'account-1',
    workspace_id: 'workspace-1',
    platform: 'instagram',
    platform_user_id: 'ig_user_123',
    username: 'testuser_ig',
    email: 'test@example.com',
    profile_picture_url: 'https://example.com/pic.jpg',
    status: 'connected',
    scopes: ['instagram_basic'],
    token_expires_at: '2025-12-31T00:00:00Z',
    connected_at: '2024-01-01T00:00:00Z',
    updated_at: '2024-01-01T00:00:00Z',
  },
  {
    id: 'account-2',
    workspace_id: 'workspace-1',
    platform: 'youtube',
    platform_user_id: 'yt_channel_456',
    username: 'testuser_yt',
    email: undefined,
    profile_picture_url: undefined,
    status: 'connected',
    scopes: ['youtube.readonly'],
    token_expires_at: undefined,
    connected_at: '2024-01-15T00:00:00Z',
    updated_at: '2024-01-15T00:00:00Z',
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

describe('Schedule', () => {
  let mockUseSchedulePost: any;
  let mockUseScheduledPosts: any;

  beforeEach(() => {
    mockUseSchedulePost = {
      mutateAsync: jest.fn().mockResolvedValue({
        id: 'post-1',
        state: 'draft',
      }),
      isPending: false,
      isError: false,
    };
    mockUseScheduledPosts = {
      refetch: jest.fn(),
    };

    (useSchedulePost as jest.Mock).mockReturnValue(mockUseSchedulePost);
    (useScheduledPosts as jest.Mock).mockReturnValue(mockUseScheduledPosts);
  });

  afterEach(() => {
    jest.clearAllMocks();
  });

  it('renders schedule form', () => {
    render(<Schedule accounts={mockAccounts} />, { wrapper: createWrapper() });

    expect(screen.getByRole('heading', { name: 'Schedule Post' })).toBeInTheDocument();
    expect(screen.getByRole('combobox', { name: /Social Account/i })).toBeInTheDocument();
    expect(screen.getByRole('combobox', { name: /Category/i })).toBeInTheDocument();
    expect(screen.getByPlaceholderText(/YYYY-MM-DDTHH:MM/)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Schedule Post/i })).toBeInTheDocument();
  });

  it('renders account options', () => {
    render(<Schedule accounts={mockAccounts} />, { wrapper: createWrapper() });

    const select = screen.getByRole('combobox', { name: /Social Account/i });
    fireEvent.click(select);

    expect(screen.getByText('testuser_ig (instagram)')).toBeInTheDocument();
    expect(screen.getByText('testuser_yt (youtube)')).toBeInTheDocument();
  });

  it('renders category options', () => {
    render(<Schedule accounts={mockAccounts} />, { wrapper: createWrapper() });

    const select = screen.getByRole('combobox', { name: /Category/i });
    fireEvent.click(select);

    expect(screen.getByText('Shorts')).toBeInTheDocument();
    expect(screen.getByText('Reels')).toBeInTheDocument();
  });

  it('disables schedule button when no account selected', () => {
    render(<Schedule accounts={mockAccounts} />, { wrapper: createWrapper() });

    const scheduleButton = screen.getByRole('button', { name: /Schedule Post/i });
    expect(scheduleButton).toBeDisabled();
  });

  it('schedules a post with valid data', async () => {
    render(<Schedule accounts={mockAccounts} />, { wrapper: createWrapper() });

    const accountSelect = screen.getByRole('combobox', { name: /Social Account/i });
    fireEvent.change(accountSelect, { target: { value: 'account-1' } });

    const categorySelect = screen.getByRole('combobox', { name: /Category/i });
    fireEvent.change(categorySelect, { target: { value: 'reels' } });

    const scheduleButton = screen.getByRole('button', { name: /Schedule Post/i });
    fireEvent.click(scheduleButton);

    await waitFor(() => {
      expect(mockUseSchedulePost.mutateAsync).toHaveBeenCalledWith({
        social_account_id: 'account-1',
        category: 'reels',
        metadata: null,
        due_at: null,
        clip_version_id: null,
      });
    });
  });

  it('shows loading state while scheduling', async () => {
    mockUseSchedulePost.isPending = true;

    render(<Schedule accounts={mockAccounts} />, { wrapper: createWrapper() });

    const accountSelect = screen.getByRole('combobox', { name: /Social Account/i });
    fireEvent.click(accountSelect);
    fireEvent.click(screen.getByText('testuser_ig (instagram)'));

    const scheduleButton = screen.getByRole('button', { name: /Schedule Post/i });
    expect(scheduleButton).toBeDisabled();
  });

  it('calls onSuccess after successful schedule', async () => {
    const onSuccess = jest.fn();
    render(<Schedule accounts={mockAccounts} onSuccess={onSuccess} />, {
      wrapper: createWrapper(),
    });

    const accountSelect = screen.getByRole('combobox', { name: /Social Account/i });
    fireEvent.change(accountSelect, { target: { value: 'account-1' } });

    const scheduleButton = screen.getByRole('button', { name: /Schedule Post/i });
    fireEvent.click(scheduleButton);

    await waitFor(() => {
      expect(onSuccess).toHaveBeenCalled();
    });
  });

  it('refetches scheduled posts after schedule', async () => {
    render(<Schedule accounts={mockAccounts} />, { wrapper: createWrapper() });

    const accountSelect = screen.getByRole('combobox', { name: /Social Account/i });
    fireEvent.change(accountSelect, { target: { value: 'account-1' } });

    const scheduleButton = screen.getByRole('button', { name: /Schedule Post/i });
    fireEvent.click(scheduleButton);

    await waitFor(() => {
      expect(mockUseScheduledPosts.refetch).toHaveBeenCalled();
    });
  });

  it('shows error when schedule fails', async () => {
    mockUseSchedulePost.mutateAsync = jest.fn().mockRejectedValue(new Error('Schedule failed'));

    render(<Schedule accounts={mockAccounts} />, { wrapper: createWrapper() });

    const accountSelect = screen.getByRole('combobox', { name: /Social Account/i });
    fireEvent.change(accountSelect, { target: { value: 'account-1' } });

    const scheduleButton = screen.getByRole('button', { name: /Schedule Post/i });
    fireEvent.click(scheduleButton);

    await waitFor(() => {
      expect(screen.getByText(/Failed to schedule post/i)).toBeInTheDocument();
    });
  });
});
