// PUB-002 tests for ScheduledDetail component

import { render, screen, fireEvent, waitFor, act } from '@testing-library/react';
import { ScheduledDetail } from '@/components/publishing/scheduled-detail';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ReactNode } from 'react';

// Mock the hooks
jest.mock('@/hooks/usePublishing', () => ({
  useScheduledPost: jest.fn(),
  useApprovePost: jest.fn(),
  useCancelPost: jest.fn(),
  useRetryPost: jest.fn(),
  useReconcile: jest.fn(),
}));

import {
  useScheduledPost,
  useApprovePost,
  useCancelPost,
  useRetryPost,
  useReconcile,
} from '@/hooks/usePublishing';

const mockPost = {
  id: 'post-1',
  workspace_id: 'workspace-1',
  clip_version_id: null,
  social_account_id: 'account-1',
  category: 'shorts',
  metadata: { key: 'value' },
  due_at: '2025-12-31T00:00:00Z',
  state: 'awaiting_approval' as const,
  created_at: '2024-01-01T00:00:00Z',
  updated_at: '2024-01-01T00:00:00Z',
  attempts: [],
  platform_posts: [],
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

describe('ScheduledDetail', () => {
  let mockUseScheduledPost: any;
  let mockUseApprovePost: any;
  let mockUseCancelPost: any;
  let mockUseRetryPost: any;
  let mockUseReconcile: any;

  beforeEach(() => {
    mockUseScheduledPost = {
      data: mockPost,
      isLoading: false,
      error: null,
      refetch: jest.fn(),
    };
    mockUseApprovePost = {
      mutateAsync: jest.fn().mockResolvedValue({ ...mockPost, state: 'scheduled' }),
      isPending: false,
      isError: false,
    };
    mockUseCancelPost = {
      mutateAsync: jest.fn().mockResolvedValue({ ...mockPost, state: 'cancelled' }),
      isPending: false,
      isError: false,
    };
    mockUseRetryPost = {
      mutateAsync: jest.fn().mockResolvedValue({ ...mockPost, state: 'scheduled' }),
      isPending: false,
      isError: false,
    };
    mockUseReconcile = {
      mutateAsync: jest.fn().mockResolvedValue({
        reconciled: 1,
        results: [
          {
            scheduled_post_id: 'post-1',
            state: 'published',
            action_taken: 'updated_from_platform',
          },
        ],
      }),
      isPending: false,
      isError: false,
    };

    (useScheduledPost as jest.Mock).mockReturnValue(mockUseScheduledPost);
    (useApprovePost as jest.Mock).mockReturnValue(mockUseApprovePost);
    (useCancelPost as jest.Mock).mockReturnValue(mockUseCancelPost);
    (useRetryPost as jest.Mock).mockReturnValue(mockUseRetryPost);
    (useReconcile as jest.Mock).mockReturnValue(mockUseReconcile);
  });

  afterEach(() => {
    jest.clearAllMocks();
  });

  it('renders post details', () => {
    render(<ScheduledDetail postId="post-1" />, { wrapper: createWrapper() });

    expect(screen.getByText('Post Details')).toBeInTheDocument();
    expect(screen.getByText(/post-1/)).toBeInTheDocument();
    expect(screen.getByText('shorts')).toBeInTheDocument();
    expect(screen.getByText(/awaiting approval/i)).toBeInTheDocument();
  });

  it('shows loading state', () => {
    mockUseScheduledPost.isLoading = true;
    mockUseScheduledPost.data = null;

    render(<ScheduledDetail postId="post-1" />, { wrapper: createWrapper() });

    expect(screen.getByText(/Loading post details/i)).toBeInTheDocument();
  });

  it('shows error state when API fails', () => {
    mockUseScheduledPost.error = new Error('Failed to load');
    mockUseScheduledPost.isLoading = false;
    mockUseScheduledPost.data = null;

    render(<ScheduledDetail postId="post-1" />, { wrapper: createWrapper() });

    expect(screen.getByText(/Failed to load post details/i)).toBeInTheDocument();
  });

  it('approves a post in awaiting_approval state', async () => {
    render(<ScheduledDetail postId="post-1" />, { wrapper: createWrapper() });

    const approveButton = screen.getByRole('button', { name: /Approve/i });
    expect(approveButton).toBeInTheDocument();

    fireEvent.click(approveButton);

    await waitFor(() => {
      expect(mockUseApprovePost.mutateAsync).toHaveBeenCalledWith({ id: 'post-1', data: {} });
    });
  });

  it('cancels a post', async () => {
    render(<ScheduledDetail postId="post-1" />, { wrapper: createWrapper() });

    const cancelButton = screen.getByRole('button', { name: /Cancel/i });
    expect(cancelButton).toBeInTheDocument();

    const originalConfirm = window.confirm;
    window.confirm = jest.fn(() => true);

    fireEvent.click(cancelButton);

    await waitFor(() => {
      expect(mockUseCancelPost.mutateAsync).toHaveBeenCalledWith({ id: 'post-1', data: {} });
    });

    window.confirm = originalConfirm;
  });

  it('retries a failed post', async () => {
    mockUseScheduledPost.data = { ...mockPost, state: 'failed' };

    render(<ScheduledDetail postId="post-1" />, { wrapper: createWrapper() });

    const retryButton = screen.getByRole('button', { name: /Retry/i });
    expect(retryButton).toBeInTheDocument();

    fireEvent.click(retryButton);

    await waitFor(() => {
      expect(mockUseRetryPost.mutateAsync).toHaveBeenCalledWith({ id: 'post-1', data: {} });
    });
  });

  it('shows reconcile button for unknown_outcome posts', async () => {
    mockUseScheduledPost.data = { ...mockPost, state: 'unknown_outcome' };

    render(<ScheduledDetail postId="post-1" />, { wrapper: createWrapper() });

    const reconcileButton = screen.getByRole('button', { name: /Reconcile/i });
    expect(reconcileButton).toBeInTheDocument();
  });

  it('reconciles a post when clicking reconcile button', async () => {
    mockUseScheduledPost.data = { ...mockPost, state: 'unknown_outcome' };

    render(<ScheduledDetail postId="post-1" />, { wrapper: createWrapper() });

    const reconcileButton = screen.getByRole('button', { name: /Reconcile/i });
    fireEvent.click(reconcileButton);

    await waitFor(() => {
      expect(mockUseReconcile.mutateAsync).toHaveBeenCalledWith({ post_id: 'post-1' });
    });
  });

  it('shows reconciliation result', async () => {
    mockUseScheduledPost.data = { ...mockPost, state: 'unknown_outcome' };

    render(<ScheduledDetail postId="post-1" />, { wrapper: createWrapper() });

    const reconcileButton = screen.getByRole('button', { name: /Reconcile/i });
    fireEvent.click(reconcileButton);

    await waitFor(() => {
      expect(screen.getByText(/Reconciliation complete/i)).toBeInTheDocument();
      expect(screen.getByText(/1 post\(s\) reconciled/i)).toBeInTheDocument();
    });
  });

  it('shows platform posts when present', () => {
    mockUseScheduledPost.data = {
      ...mockPost,
      platform_posts: [
        {
          id: 'platform-1',
          scheduled_post_id: 'post-1',
          external_post_id: 'ext_123',
          permalink: 'https://instagram.com/p/ext_123',
          published_at: '2025-12-31T00:00:00Z',
          created_at: '2025-12-31T00:00:00Z',
        },
      ],
    };

    render(<ScheduledDetail postId="post-1" />, { wrapper: createWrapper() });

    expect(screen.getByText('ext_123')).toBeInTheDocument();
    expect(screen.getByText('View on Platform')).toBeInTheDocument();
  });

  it('shows no platform posts message when empty', () => {
    render(<ScheduledDetail postId="post-1" />, { wrapper: createWrapper() });

    expect(screen.getByText(/No platform posts recorded yet/i)).toBeInTheDocument();
  });

  it('shows no publishing attempts message when empty', () => {
    render(<ScheduledDetail postId="post-1" />, { wrapper: createWrapper() });

    expect(screen.getByText(/No publishing attempts recorded/i)).toBeInTheDocument();
  });

  it('does not show approve button when not in awaiting_approval state', () => {
    mockUseScheduledPost.data = { ...mockPost, state: 'scheduled' };

    render(<ScheduledDetail postId="post-1" />, { wrapper: createWrapper() });

    expect(screen.queryByRole('button', { name: /Approve/i })).not.toBeInTheDocument();
  });
});
