// PUB-001 tests for usePublishing hook

import { renderHook, act, waitFor } from '@testing-library/react';
import {
  useSocialAccounts,
  useConnectSocialAccount,
  useOAuthCallback,
  useDisconnectSocialAccount,
  usePublishingPolicies,
  useCreatePublishingPolicy,
  useUpdatePublishingPolicy,
  useScheduledPosts,
  useScheduledPost,
  useSchedulePost,
  useApprovePost,
  useCancelPost,
  useRetryPost,
  useReconcile,
  publishingKeys,
  useSchedules,
  useSchedule,
  useCreateSchedule,
  useUpdateSchedule,
  useDeleteSchedule,
  usePolicyRules,
  useCreatePolicyRule,
  useAutoPublish,
} from '@/hooks/usePublishing';
import { api } from '@/lib/api';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ReactNode } from 'react';

// Mock the api module
jest.mock('@/lib/api', () => ({
  api: {
    get: jest.fn(),
    post: jest.fn(),
    patch: jest.fn(),
    delete: jest.fn(),
  },
  endpoints: {
    publishing: {
      accounts: '/publishing/accounts',
      connect: '/publishing/accounts/connect',
      callback: '/publishing/accounts/oauth/callback',
      disconnect: (accountId: string) => `/publishing/accounts/${accountId}`,
      policies: '/publishing/policies',
      schedule: '/publishing/schedule',
      scheduled: '/publishing/scheduled',
      scheduledById: (id: string) => `/publishing/scheduled/${id}`,
      approve: (id: string) => `/publishing/scheduled/${id}/approve`,
      cancel: (id: string) => `/publishing/scheduled/${id}/cancel`,
      retry: (id: string) => `/publishing/scheduled/${id}/retry`,
      reconcile: '/publishing/reconcile',
      schedules: '/publishing/schedules',
      scheduleById: (id: string) => `/publishing/schedules/${id}`,
      policyRules: (policyId: string) => `/publishing/policies/${policyId}/rules`,
      autoPublish: '/publishing/auto-publish',
    },
  },
}));

const mockGet = api.get as jest.Mock;
const mockPost = api.post as jest.Mock;
const mockPatch = api.patch as jest.Mock;
const mockDelete = api.delete as jest.Mock;

const mockAccount = {
  id: 'account-1',
  workspace_id: 'workspace-1',
  platform: 'instagram',
  platform_user_id: 'ig_user_123',
  username: 'testuser',
  email: 'test@example.com',
  profile_picture_url: 'https://example.com/pic.jpg',
  status: 'connected' as const,
  scopes: ['instagram_basic'],
  token_expires_at: '2025-12-31T00:00:00Z',
  connected_at: '2024-01-01T00:00:00Z',
  updated_at: '2024-01-01T00:00:00Z',
};

const mockAccountList = {
  items: [mockAccount],
  total: 1,
  page: 1,
  page_size: 10,
  total_pages: 1,
  has_next: false,
  has_prev: false,
};

const mockConnectResponse = {
  authorization_url: 'https://instagram.com/oauth/authorize?state=abc123',
  state: 'abc123',
};

const mockCallbackResponse = {
  account_id: 'account-1',
  platform: 'instagram',
  username: 'testuser',
  status: 'connected',
};

const mockPolicy = {
  id: 'policy-1',
  workspace_id: 'workspace-1',
  social_account_id: 'account-1',
  category: 'default',
  mode: 'manual' as const,
  auto_publish_enabled: false,
  require_approval: true,
  created_at: '2024-01-01T00:00:00Z',
  updated_at: '2024-01-01T00:00:00Z',
};

const mockScheduledPost = {
  id: 'post-1',
  workspace_id: 'workspace-1',
  clip_version_id: null,
  social_account_id: 'account-1',
  category: 'shorts',
  metadata: null,
  due_at: '2025-12-31T00:00:00Z',
  state: 'draft' as const,
  created_at: '2024-01-01T00:00:00Z',
  updated_at: '2024-01-01T00:00:00Z',
};

const mockScheduledPostList = {
  items: [mockScheduledPost],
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

describe('useSocialAccounts', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('fetches connected social accounts', async () => {
    mockGet.mockResolvedValue(mockAccountList);

    const { result } = renderHook(() => useSocialAccounts(), {
      wrapper: createWrapper(),
    });

    expect(result.current.isLoading).toBe(true);

    await waitFor(() => expect(result.current.isSuccess).toBe(true));

    expect(mockGet).toHaveBeenCalledWith('/publishing/accounts');
    expect(result.current.data?.items?.length).toBe(1);
    expect(result.current.data?.items?.[0]?.username).toBe('testuser');
  });

  it('returns error when API fails', async () => {
    mockGet.mockRejectedValue(new Error('Network error'));

    const { result } = renderHook(() => useSocialAccounts(), {
      wrapper: createWrapper(),
    });

    await waitFor(() => expect(result.current.isError).toBe(true));
    expect(result.current.error).toBeInstanceOf(Error);
  });
});

describe('useConnectSocialAccount', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('requests OAuth authorization URL', async () => {
    mockPost.mockResolvedValue(mockConnectResponse);

    const { result } = renderHook(() => useConnectSocialAccount(), {
      wrapper: createWrapper(),
    });

    const response = await result.current.mutateAsync({
      platform: 'instagram',
      redirect_uri: 'http://localhost:3000/publishing/oauth/callback',
    });

    expect(mockPost).toHaveBeenCalledWith('/publishing/accounts/connect', {
      platform: 'instagram',
      redirect_uri: 'http://localhost:3000/publishing/oauth/callback',
    });
    expect(response.authorization_url).toBe(mockConnectResponse.authorization_url);
  });

  it('returns error when connect fails', async () => {
    mockPost.mockRejectedValue(new Error('Connect failed'));

    const { result } = renderHook(() => useConnectSocialAccount(), {
      wrapper: createWrapper(),
    });

    await act(async () => {
      await result.current.mutateAsync({ platform: 'instagram' }).catch(() => {});
    });

    await waitFor(() => expect(result.current.isError).toBe(true));
  });
});

describe('useOAuthCallback', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('exchanges code for tokens and creates social account', async () => {
    mockPost.mockResolvedValue(mockCallbackResponse);

    const { result } = renderHook(() => useOAuthCallback(), {
      wrapper: createWrapper(),
    });

    await act(async () => {
      const response = await result.current.mutateAsync({
        code: 'auth_code_123',
        state: 'abc123',
        platform: 'instagram',
      });
    });

    expect(mockPost).toHaveBeenCalledWith('/publishing/accounts/oauth/callback', {
      code: 'auth_code_123',
      state: 'abc123',
      platform: 'instagram',
    });
  });
});

describe('useDisconnectSocialAccount', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('disconnects a social account', async () => {
    mockDelete.mockResolvedValue({ message: 'Account disconnected' });

    const { result } = renderHook(() => useDisconnectSocialAccount(), {
      wrapper: createWrapper(),
    });

    let response: { message: string } | undefined;
    await act(async () => {
      response = await result.current.mutateAsync('account-1');
    });

    expect(mockDelete).toHaveBeenCalledWith('/publishing/accounts/account-1');
    expect(response?.message).toBe('Account disconnected');
  });
});

describe('usePublishingPolicies', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('fetches publishing policies', async () => {
    mockGet.mockResolvedValue([mockPolicy]);

    const { result } = renderHook(() => usePublishingPolicies(), {
      wrapper: createWrapper(),
    });

    await waitFor(() => expect(result.current.isSuccess).toBe(true));

    expect(mockGet).toHaveBeenCalledWith('/publishing/policies');
    expect(result.current.data).toHaveLength(1);
    expect(result.current.data?.[0]?.mode).toBe('manual');
  });
});

describe('useCreatePublishingPolicy', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('creates a publishing policy', async () => {
    mockPost.mockResolvedValue(mockPolicy);

    const { result } = renderHook(() => useCreatePublishingPolicy(), {
      wrapper: createWrapper(),
    });

    const response = await result.current.mutateAsync({
      category: 'default',
      mode: 'manual',
    });

    expect(mockPost).toHaveBeenCalledWith('/publishing/policies', {
      category: 'default',
      mode: 'manual',
    });
    expect(response.id).toBe(mockPolicy.id);
  });
});

describe('useUpdatePublishingPolicy', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('updates a publishing policy', async () => {
    const updatedPolicy = { ...mockPolicy, mode: 'automatic' as const };
    mockPatch.mockResolvedValue(updatedPolicy);

    const { result } = renderHook(() => useUpdatePublishingPolicy(), {
      wrapper: createWrapper(),
    });

    const response = await result.current.mutateAsync({
      id: 'policy-1',
      data: { mode: 'automatic' },
    });

    expect(mockPatch).toHaveBeenCalledWith('/publishing/policies/policy-1', {
      mode: 'automatic',
    });
    expect(response.mode).toBe('automatic');
  });
});

describe('publishingKeys', () => {
  it('exports stable query keys', () => {
    expect(publishingKeys.all).toEqual(['publishing']);
    expect(publishingKeys.accounts()).toEqual(['publishing', 'accounts']);
    expect(publishingKeys.account('account-1')).toEqual(['publishing', 'accounts', 'account-1']);
    expect(publishingKeys.policies()).toEqual(['publishing', 'policies']);
    expect(publishingKeys.policy('policy-1')).toEqual(['publishing', 'policies', 'policy-1']);
    expect(publishingKeys.scheduled()).toEqual(['publishing', 'scheduled']);
    expect(publishingKeys.scheduledById('post-1')).toEqual(['publishing', 'scheduled', 'post-1']);
  });
});

// --- PUB-002: Scheduled posts hooks ---

describe('useScheduledPosts', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('fetches scheduled posts list', async () => {
    mockGet.mockResolvedValue(mockScheduledPostList);

    const { result } = renderHook(() => useScheduledPosts(), {
      wrapper: createWrapper(),
    });

    await waitFor(() => expect(result.current.isSuccess).toBe(true));

    expect(mockGet).toHaveBeenCalledWith('/publishing/scheduled');
    expect(result.current.data?.items?.length).toBe(1);
    expect(result.current.data?.items?.[0]?.id).toBe('post-1');
  });

  it('fetches scheduled posts with filters', async () => {
    mockGet.mockResolvedValue(mockScheduledPostList);

    const { result } = renderHook(
      () => useScheduledPosts({ page: 1, page_size: 10, state: 'scheduled' }),
      { wrapper: createWrapper() }
    );

    await waitFor(() => expect(result.current.isSuccess).toBe(true));

    const url = mockGet.mock.calls[0][0];
    expect(url).toContain('/publishing/scheduled');
    expect(url).toContain('page=1');
    expect(url).toContain('page_size=10');
    expect(url).toContain('state=scheduled');
  });

  it('returns error when API fails', async () => {
    mockGet.mockRejectedValue(new Error('Network error'));

    const { result } = renderHook(() => useScheduledPosts(), {
      wrapper: createWrapper(),
    });

    await waitFor(() => expect(result.current.isError).toBe(true));
  });
});

describe('useScheduledPost', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('fetches a single scheduled post by id', async () => {
    mockGet.mockResolvedValue(mockScheduledPost);

    const { result } = renderHook(() => useScheduledPost('post-1'), {
      wrapper: createWrapper(),
    });

    await waitFor(() => expect(result.current.isSuccess).toBe(true));

    expect(mockGet).toHaveBeenCalledWith('/publishing/scheduled/post-1');
    expect(result.current.data?.id).toBe('post-1');
  });

  it('does not fetch when id is null', () => {
    const { result } = renderHook(() => useScheduledPost(null), {
      wrapper: createWrapper(),
    });

    expect(result.current.isLoading).toBe(false);
    expect(mockGet).not.toHaveBeenCalled();
  });
});

describe('useSchedulePost', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('schedules a post', async () => {
    mockPost.mockResolvedValue(mockScheduledPost);

    const { result } = renderHook(() => useSchedulePost(), {
      wrapper: createWrapper(),
    });

    const response = await result.current.mutateAsync({
      social_account_id: 'account-1',
      category: 'shorts',
      due_at: '2025-12-31T00:00:00Z',
    });

    expect(mockPost).toHaveBeenCalledWith('/publishing/schedule', {
      social_account_id: 'account-1',
      category: 'shorts',
      due_at: '2025-12-31T00:00:00Z',
    });
    expect(response.id).toBe('post-1');
  });

  it('returns error when schedule fails', async () => {
    mockPost.mockRejectedValue(new Error('Schedule failed'));

    const { result } = renderHook(() => useSchedulePost(), {
      wrapper: createWrapper(),
    });

    await act(async () => {
      await result.current
        .mutateAsync({ social_account_id: 'account-1', category: 'shorts' })
        .catch(() => {});
    });

    await waitFor(() => expect(result.current.isError).toBe(true));
  });
});

describe('useApprovePost', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('approves a scheduled post', async () => {
    const approvedPost = { ...mockScheduledPost, state: 'scheduled' as const };
    mockPost.mockResolvedValue(approvedPost);

    const { result } = renderHook(() => useApprovePost(), {
      wrapper: createWrapper(),
    });

    const response = await result.current.mutateAsync({ id: 'post-1', data: {} });

    expect(mockPost).toHaveBeenCalledWith('/publishing/scheduled/post-1/approve', {});
    expect(response.state).toBe('scheduled');
  });
});

describe('useCancelPost', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('cancels a scheduled post', async () => {
    const cancelledPost = { ...mockScheduledPost, state: 'cancelled' as const };
    mockPost.mockResolvedValue(cancelledPost);

    const { result } = renderHook(() => useCancelPost(), {
      wrapper: createWrapper(),
    });

    const response = await result.current.mutateAsync({ id: 'post-1', data: {} });

    expect(mockPost).toHaveBeenCalledWith('/publishing/scheduled/post-1/cancel', {});
    expect(response.state).toBe('cancelled');
  });
});

describe('useRetryPost', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('retries a failed post', async () => {
    const retriedPost = { ...mockScheduledPost, state: 'scheduled' as const };
    mockPost.mockResolvedValue(retriedPost);

    const { result } = renderHook(() => useRetryPost(), {
      wrapper: createWrapper(),
    });

    const response = await result.current.mutateAsync({ id: 'post-1', data: {} });

    expect(mockPost).toHaveBeenCalledWith('/publishing/scheduled/post-1/retry', {});
    expect(response.state).toBe('scheduled');
  });
});

describe('useReconcile', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('reconciles unknown outcome posts', async () => {
    const mockReconcileResponse = {
      reconciled: 1,
      results: [
        {
          scheduled_post_id: 'post-1',
          state: 'published',
          action_taken: 'updated_from_platform',
        },
      ],
    };
    mockPost.mockResolvedValue(mockReconcileResponse);

    const { result } = renderHook(() => useReconcile(), {
      wrapper: createWrapper(),
    });

    const response = await result.current.mutateAsync({ post_id: 'post-1' });

    expect(mockPost).toHaveBeenCalledWith('/publishing/reconcile', { post_id: 'post-1' });
    expect(response.reconciled).toBe(1);
    expect(response.results).toHaveLength(1);
  });

  it('reconciles all posts when no post_id provided', async () => {
    const mockReconcileResponse = {
      reconciled: 0,
      results: [],
    };
    mockPost.mockResolvedValue(mockReconcileResponse);

    const { result } = renderHook(() => useReconcile(), {
      wrapper: createWrapper(),
    });

    const response = await result.current.mutateAsync();

    expect(mockPost).toHaveBeenCalledWith('/publishing/reconcile', {});
    expect(response.reconciled).toBe(0);
  });
});

// --- PUB-003: Publishing Schedule hooks ---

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

const mockPolicyRule = {
  id: 'rule-1',
  policy_id: 'policy-1',
  condition_type: 'clip_count',
  condition_value: '5',
  action: 'auto_publish',
  priority: 1,
  created_at: '2024-01-01T00:00:00Z',
};

const mockPolicyRuleList = {
  items: [mockPolicyRule],
  total: 1,
};

describe('useSchedules', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('fetches schedules list', async () => {
    mockGet.mockResolvedValue(mockScheduleList);

    const { result } = renderHook(() => useSchedules(), {
      wrapper: createWrapper(),
    });

    await waitFor(() => expect(result.current.isSuccess).toBe(true));

    expect(mockGet).toHaveBeenCalledWith('/publishing/schedules');
    expect(result.current.data?.items?.length).toBe(1);
    expect(result.current.data?.items?.[0]?.id).toBe('schedule-1');
  });

  it('fetches schedules with state filter', async () => {
    mockGet.mockResolvedValue(mockScheduleList);

    const { result } = renderHook(() => useSchedules({ state: 'active' }), {
      wrapper: createWrapper(),
    });

    await waitFor(() => expect(result.current.isSuccess).toBe(true));

    const url = mockGet.mock.calls[0][0];
    expect(url).toContain('/publishing/schedules');
    expect(url).toContain('state=active');
  });

  it('returns error when API fails', async () => {
    mockGet.mockRejectedValue(new Error('Network error'));

    const { result } = renderHook(() => useSchedules(), {
      wrapper: createWrapper(),
    });

    await waitFor(() => expect(result.current.isError).toBe(true));
  });
});

describe('useSchedule', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('fetches a single schedule by id', async () => {
    mockGet.mockResolvedValue(mockSchedule);

    const { result } = renderHook(() => useSchedule('schedule-1'), {
      wrapper: createWrapper(),
    });

    await waitFor(() => expect(result.current.isSuccess).toBe(true));

    expect(mockGet).toHaveBeenCalledWith('/publishing/schedules/schedule-1');
    expect(result.current.data?.id).toBe('schedule-1');
  });

  it('does not fetch when id is null', () => {
    const { result } = renderHook(() => useSchedule(null), {
      wrapper: createWrapper(),
    });

    expect(result.current.isLoading).toBe(false);
    expect(mockGet).not.toHaveBeenCalled();
  });
});

describe('useCreateSchedule', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('creates a schedule', async () => {
    mockPost.mockResolvedValue(mockSchedule);

    const { result } = renderHook(() => useCreateSchedule(), {
      wrapper: createWrapper(),
    });

    const response = await result.current.mutateAsync({
      social_account_id: 'account-1',
      category: 'reels',
      cron_expression: '0 9 * * *',
    });

    expect(mockPost).toHaveBeenCalledWith('/publishing/schedules', {
      social_account_id: 'account-1',
      category: 'reels',
      cron_expression: '0 9 * * *',
    });
    expect(response.id).toBe(mockSchedule.id);
  });

  it('returns error when schedule creation fails', async () => {
    mockPost.mockRejectedValue(new Error('Schedule creation failed'));

    const { result } = renderHook(() => useCreateSchedule(), {
      wrapper: createWrapper(),
    });

    await act(async () => {
      await result.current
        .mutateAsync({
          social_account_id: 'account-1',
          category: 'reels',
          cron_expression: '0 9 * * *',
        })
        .catch(() => {});
    });

    await waitFor(() => expect(result.current.isError).toBe(true));
  });
});

describe('useUpdateSchedule', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('updates a schedule', async () => {
    const updatedSchedule = { ...mockSchedule, state: 'paused' };
    mockPatch.mockResolvedValue(updatedSchedule);

    const { result } = renderHook(() => useUpdateSchedule(), {
      wrapper: createWrapper(),
    });

    const response = await result.current.mutateAsync({
      id: 'schedule-1',
      data: { state: 'paused' },
    });

    expect(mockPatch).toHaveBeenCalledWith('/publishing/schedules/schedule-1', {
      state: 'paused',
    });
    expect(response.state).toBe('paused');
  });
});

describe('useDeleteSchedule', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('deletes a schedule', async () => {
    mockDelete.mockResolvedValue({});

    const { result } = renderHook(() => useDeleteSchedule(), {
      wrapper: createWrapper(),
    });

    const response = await result.current.mutateAsync('schedule-1');

    expect(mockDelete).toHaveBeenCalledWith('/publishing/schedules/schedule-1');
    expect(response).toEqual({});
  });
});

describe('usePolicyRules', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('fetches policy rules for a policy', async () => {
    mockGet.mockResolvedValue(mockPolicyRuleList);

    const { result } = renderHook(() => usePolicyRules('policy-1'), {
      wrapper: createWrapper(),
    });

    await waitFor(() => expect(result.current.isSuccess).toBe(true));

    expect(mockGet).toHaveBeenCalledWith('/publishing/policies/policy-1/rules');
    expect(result.current.data?.items?.length).toBe(1);
    expect(result.current.data?.items?.[0]?.id).toBe('rule-1');
  });

  it('does not fetch when policyId is empty', () => {
    const { result } = renderHook(() => usePolicyRules(''), {
      wrapper: createWrapper(),
    });

    expect(result.current.isLoading).toBe(false);
    expect(mockGet).not.toHaveBeenCalled();
  });
});

describe('useCreatePolicyRule', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('creates a policy rule', async () => {
    mockPost.mockResolvedValue(mockPolicyRule);

    const { result } = renderHook(() => useCreatePolicyRule(), {
      wrapper: createWrapper(),
    });

    const response = await result.current.mutateAsync({
      policyId: 'policy-1',
      data: {
        condition_type: 'clip_count',
        condition_value: '5',
        action: 'auto_publish',
        priority: 1,
      },
    });

    expect(mockPost).toHaveBeenCalledWith('/publishing/policies/policy-1/rules', {
      condition_type: 'clip_count',
      condition_value: '5',
      action: 'auto_publish',
      priority: 1,
    });
    expect(response.id).toBe(mockPolicyRule.id);
  });
});

describe('useAutoPublish', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('triggers auto-publish evaluation', async () => {
    const mockTriggerResponse = {
      evaluated_policies: 3,
      auto_published: 1,
      requires_approval: 1,
      skipped: 1,
      results: [],
    };
    mockPost.mockResolvedValue(mockTriggerResponse);

    const { result } = renderHook(() => useAutoPublish(), {
      wrapper: createWrapper(),
    });

    const response = await result.current.mutateAsync({
      policy_id: 'policy-1',
      clip_context: { clip_id: 'clip-1' },
    });

    expect(mockPost).toHaveBeenCalledWith('/publishing/auto-publish', {
      policy_id: 'policy-1',
      clip_context: { clip_id: 'clip-1' },
    });
    expect(response.evaluated_policies).toBe(3);
    expect(response.auto_published).toBe(1);
  });
});

describe('publishingKeys', () => {
  it('exports stable PUB-003 query keys', () => {
    expect(publishingKeys.schedules()).toEqual(['publishing', 'schedules']);
    expect(publishingKeys.scheduleById('schedule-1')).toEqual([
      'publishing',
      'schedules',
      'schedule-1',
    ]);
    expect(publishingKeys.policyRules('policy-1')).toEqual([
      'publishing',
      'policies',
      'policy-1',
      'rules',
    ]);
  });
});
