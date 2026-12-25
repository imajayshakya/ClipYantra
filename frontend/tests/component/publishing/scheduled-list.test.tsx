// PUB-002 tests for ScheduledList component

import { render, screen, fireEvent, waitFor, act } from '@testing-library/react';
import { ScheduledList } from '@/components/publishing/scheduled-list';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ReactNode } from 'react';

// Mock the hook
jest.mock('@/hooks/usePublishing', () => ({
  useScheduledPosts: jest.fn(),
  useCancelPost: jest.fn(),
  useRetryPost: jest.fn(),
}));

import { useScheduledPosts, useCancelPost, useRetryPost } from '@/hooks/usePublishing';

const mockPosts = [
  {
    id: 'post-1',
    workspace_id: 'workspace-1',
    clip_version_id: null,
    social_account_id: 'account-1',
    category: 'shorts',
    metadata: null,
    due_at: '2025-12-31T00:00:00Z',
    state: 'scheduled' as const,
    created_at: '2024-01-01T00:00:00Z',
    updated_at: '2024-01-01T00:00:00Z',
  },
  {
    id: 'post-2',
    workspace_id: 'workspace-1',
    clip_version_id: null,
    social_account_id: 'account-2',
    category: 'reels',
    metadata: null,
    due_at: '2025-12-31T01:00:00Z',
    state: 'published' as const,
    created_at: '2024-01-01T00:00:00Z',
    updated_at: '2024-01-01T00:00:00Z',
  },
  {
    id: 'post-3',
    workspace_id: 'workspace-1',
    clip_version_id: null,
    social_account_id: 'account-1',
    category: 'feed',
    metadata: null,
    due_at: null,
    state: 'failed' as const,
    created_at: '2024-01-01T00:00:00Z',
    updated_at: '2024-01-01T00:00:00Z',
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

describe('ScheduledList', () => {
  let mockUseScheduledPosts: any;
  let mockUseCancelPost: any;
  let mockUseRetryPost: any;

  beforeEach(() => {
    mockUseScheduledPosts = {
      data: {
        items: mockPosts,
        total: 3,
        page: 1,
        page_size: 20,
        total_pages: 1,
        has_next: false,
        has_prev: false,
      },
      isLoading: false,
      error: null,
      refetch: jest.fn(),
    };
    mockUseCancelPost = {
      mutateAsync: jest.fn().mockResolvedValue({ state: 'cancelled' }),
      isPending: false,
      isError: false,
    };
    mockUseRetryPost = {
      mutateAsync: jest.fn().mockResolvedValue({ state: 'scheduled' }),
      isPending: false,
      isError: false,
    };

    (useScheduledPosts as jest.Mock).mockReturnValue(mockUseScheduledPosts);
    (useCancelPost as jest.Mock).mockReturnValue(mockUseCancelPost);
    (useRetryPost as jest.Mock).mockReturnValue(mockUseRetryPost);
  });

  afterEach(() => {
    jest.clearAllMocks();
  });

  it('renders scheduled posts list', () => {
    render(<ScheduledList />, { wrapper: createWrapper() });

    expect(screen.getByText('Scheduled Posts')).toBeInTheDocument();
    expect(screen.getByText('shorts')).toBeInTheDocument();
    expect(screen.getByText('reels')).toBeInTheDocument();
    expect(screen.getByText('feed')).toBeInTheDocument();
  });

  it('shows status badges for each post', () => {
    render(<ScheduledList />, { wrapper: createWrapper() });

    expect(screen.getByText('scheduled')).toBeInTheDocument();
    expect(screen.getByText('published')).toBeInTheDocument();
    expect(screen.getByText('failed')).toBeInTheDocument();
  });

  it('shows empty state when no posts', () => {
    mockUseScheduledPosts.data = {
      items: [],
      total: 0,
      page: 1,
      page_size: 20,
      total_pages: 0,
      has_next: false,
      has_prev: false,
    };

    render(<ScheduledList />, { wrapper: createWrapper() });

    expect(screen.getByText('No scheduled posts')).toBeInTheDocument();
  });

  it('shows loading state', () => {
    mockUseScheduledPosts.isLoading = true;

    render(<ScheduledList />, { wrapper: createWrapper() });

    expect(screen.getByText(/Loading scheduled posts/i)).toBeInTheDocument();
  });

  it('shows error state when API fails', () => {
    mockUseScheduledPosts.error = new Error('Failed to load');
    mockUseScheduledPosts.isLoading = false;

    render(<ScheduledList />, { wrapper: createWrapper() });

    expect(screen.getByText(/Failed to load scheduled posts/i)).toBeInTheDocument();
  });

  it('cancels a scheduled post when clicking trash button', async () => {
    render(<ScheduledList />, { wrapper: createWrapper() });

    const originalConfirm = window.confirm;
    window.confirm = jest.fn(() => true);

    const cancelButtons = screen.getAllByRole('button', { name: /Cancel post/i });
    expect(cancelButtons.length).toBeGreaterThan(0);

    fireEvent.click(cancelButtons[0]!);

    await waitFor(() => {
      expect(mockUseCancelPost.mutateAsync).toHaveBeenCalledWith({
        id: 'post-1',
        data: undefined,
      });
    });

    window.confirm = originalConfirm;
  });

  it('retries a failed post when clicking refresh button', async () => {
    render(<ScheduledList />, { wrapper: createWrapper() });

    const retryButtons = screen.getAllByRole('button', { name: /Retry post/i });
    expect(retryButtons.length).toBeGreaterThan(0);

    fireEvent.click(retryButtons[0]!);

    await waitFor(() => {
      expect(mockUseRetryPost.mutateAsync).toHaveBeenCalledWith({
        id: 'post-3',
        data: undefined,
      });
    });
  });

  it('filters posts by status', () => {
    render(<ScheduledList />, { wrapper: createWrapper() });

    const stateSelect = screen.getByLabelText('Status');
    fireEvent.change(stateSelect, { target: { value: 'scheduled' } });

    // After filtering, only scheduled posts should show
    expect(screen.getByText('shorts')).toBeInTheDocument();
    expect(screen.queryByText('reels')).not.toBeInTheDocument();
  });

  it('does not show cancel button for published posts', () => {
    render(<ScheduledList />, { wrapper: createWrapper() });

    // Published post should not have cancel button
    const cancelButtons = screen.getAllByRole('button', { name: /Cancel post/i });
    // Only post-1 (scheduled) should have cancel button, post-2 (published) should not
    expect(cancelButtons.length).toBe(1);
  });

  it('refetches after cancel', async () => {
    render(<ScheduledList />, { wrapper: createWrapper() });

    const originalConfirm = window.confirm;
    window.confirm = jest.fn(() => true);

    const cancelButtons = screen.getAllByRole('button', { name: /Cancel post/i });
    fireEvent.click(cancelButtons[0]!);

    await waitFor(() => {
      expect(mockUseScheduledPosts.refetch).toHaveBeenCalled();
    });

    window.confirm = originalConfirm;
  });
});
