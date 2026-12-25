'use client';

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { api, endpoints } from '@/lib/api';

// Types
export interface SocialAccount {
  id: string;
  workspace_id: string;
  platform: 'instagram' | 'facebook' | 'youtube';
  platform_user_id: string;
  username: string;
  email?: string;
  profile_picture_url?: string;
  status: 'connected' | 'disconnected' | 'error';
  scopes?: string[];
  token_expires_at?: string;
  connected_at: string;
  updated_at: string;
}

export interface SocialAccountListResponse {
  items: SocialAccount[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
  has_next: boolean;
  has_prev: boolean;
}

export interface ConnectSocialAccountRequest {
  platform: 'instagram' | 'facebook' | 'youtube';
  redirect_uri?: string;
}

export interface ConnectSocialAccountResponse {
  authorization_url: string;
  state: string;
}

export interface OAuthCallbackRequest {
  code: string;
  state: string;
  platform: 'instagram' | 'facebook' | 'youtube';
}

export interface OAuthCallbackResponse {
  account_id: string;
  platform: string;
  username: string;
  status: string;
}

export interface PublishingPolicy {
  id: string;
  workspace_id: string;
  social_account_id?: string;
  category: string;
  mode: 'manual' | 'automatic' | 'hybrid';
  auto_publish_enabled: boolean;
  require_approval: boolean;
  created_at: string;
  updated_at: string;
}

export interface CreatePublishingPolicyRequest {
  social_account_id?: string;
  category: string;
  mode: 'manual' | 'automatic' | 'hybrid';
  auto_publish_enabled?: boolean;
  require_approval?: boolean;
}

export interface UpdatePublishingPolicyRequest {
  mode?: 'manual' | 'automatic' | 'hybrid';
  auto_publish_enabled?: boolean;
  require_approval?: boolean;
}

// Scheduled post types
export interface ScheduledPost {
  id: string;
  workspace_id: string;
  clip_version_id: string | null;
  social_account_id: string;
  category: string;
  metadata: Record<string, unknown> | null;
  due_at: string | null;
  state:
    | 'draft'
    | 'awaiting_approval'
    | 'scheduled'
    | 'claimed'
    | 'uploading'
    | 'processing_on_platform'
    | 'published'
    | 'retry_wait'
    | 'unknown_outcome'
    | 'failed'
    | 'cancelled'
    | 'needs_reconnect'
    | 'rejected';
  created_at: string;
  updated_at: string;
}

export interface ScheduledPostCreate {
  clip_version_id?: string | null;
  social_account_id: string;
  category: string;
  metadata?: Record<string, unknown> | null;
  due_at?: string | null;
}

export interface ScheduledPostResponse {
  scheduled_post: ScheduledPost;
}

export interface ScheduledPostListResponse {
  items: ScheduledPost[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
  has_next: boolean;
  has_prev: boolean;
}

export interface PublishingAttemptResponse {
  id: string;
  scheduled_post_id: string;
  idempotency_key: string;
  request_hash: string | null;
  response_ref: string | null;
  state: string;
  retries: number;
  error: Record<string, unknown> | null;
  created_at: string;
  updated_at: string;
}

export interface PlatformPostResponse {
  id: string;
  scheduled_post_id: string;
  external_post_id: string;
  permalink: string | null;
  published_at: string | null;
  created_at: string;
}

export interface ApproveRequest {
  notes?: string | null;
}

export interface CancelRequest {
  reason?: string | null;
}

export interface RetryRequest {
  force?: boolean | null;
}

export interface ReconcileRequest {
  post_id?: string | null;
}

export interface ReconcileResponse {
  reconciled: number;
  results: Array<{ scheduled_post_id: string; state: string; action_taken: string }>;
}

// --- PUB-003: Publishing Schedule types ---

export type PublishingScheduleState = 'active' | 'paused' | 'completed' | 'expired';

export interface PublishingSchedule {
  id: string;
  workspace_id: string;
  clip_version_id: string | null;
  social_account_id: string;
  category: string;
  metadata: Record<string, unknown> | null;
  cron_expression: string;
  recurrence_count: number | null;
  next_run_at: string | null;
  state: PublishingScheduleState;
  created_at: string;
  updated_at: string;
}

export interface PublishingScheduleCreate {
  clip_version_id?: string | null;
  social_account_id: string;
  category: string;
  metadata?: Record<string, unknown> | null;
  cron_expression: string;
  recurrence_count?: number | null;
  next_run_at?: string | null;
  state?: PublishingScheduleState;
}

export interface PublishingScheduleUpdate {
  clip_version_id?: string | null;
  social_account_id?: string | null;
  category?: string | null;
  metadata?: Record<string, unknown> | null;
  cron_expression?: string | null;
  recurrence_count?: number | null;
  next_run_at?: string | null;
  state?: PublishingScheduleState;
}

export interface PublishingScheduleResponse {
  schedule: PublishingSchedule;
}

export interface PublishingScheduleListResponse {
  items: PublishingSchedule[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
  has_next: boolean;
  has_prev: boolean;
}

// --- PUB-003: Publishing Policy Rule types ---

export type PublishingPolicyRuleAction = 'auto_publish' | 'require_approval' | 'skip';

export interface PublishingPolicyRule {
  id: string;
  policy_id: string;
  condition_type: string;
  condition_value: string;
  action: PublishingPolicyRuleAction;
  priority: number;
  created_at: string;
}

export interface PublishingPolicyRuleCreate {
  condition_type: string;
  condition_value: string;
  action: PublishingPolicyRuleAction;
  priority?: number;
}

export interface PublishingPolicyRuleUpdate {
  condition_type?: string | null;
  condition_value?: string | null;
  action?: PublishingPolicyRuleAction | null;
  priority?: number | null;
}

export interface PublishingPolicyRuleResponse {
  rule: PublishingPolicyRule;
}

export interface PublishingPolicyRuleListResponse {
  items: PublishingPolicyRule[];
  total: number;
}

// --- PUB-003: Auto-publish trigger types ---

export interface AutoPublishTriggerRequest {
  policy_id?: string | null;
  clip_context?: Record<string, unknown> | null;
}

export interface AutoPublishTriggerResponse {
  evaluated_policies: number;
  auto_published: number;
  requires_approval: number;
  skipped: number;
  results: Array<{
    policy_id: string;
    action: string;
    reason: string;
    matched_rule: PublishingPolicyRule | null;
  }>;
}
export const publishingKeys = {
  all: ['publishing'] as const,
  accounts: () => [...publishingKeys.all, 'accounts'] as const,
  account: (id: string) => [...publishingKeys.accounts(), id] as const,
  policies: () => [...publishingKeys.all, 'policies'] as const,
  policy: (id: string) => [...publishingKeys.policies(), id] as const,
  policyRules: (id: string) => [...publishingKeys.policies(), id, 'rules'] as const,
  scheduled: () => [...publishingKeys.all, 'scheduled'] as const,
  scheduledById: (id: string) => [...publishingKeys.scheduled(), id] as const,
  schedules: () => [...publishingKeys.all, 'schedules'] as const,
  scheduleById: (id: string) => [...publishingKeys.schedules(), id] as const,
};

// API functions
const publishingApi = {
  listAccounts: async (): Promise<SocialAccountListResponse> => {
    return api.get(endpoints.publishing.accounts);
  },

  connect: async (data: ConnectSocialAccountRequest): Promise<ConnectSocialAccountResponse> => {
    return api.post(endpoints.publishing.connect, data);
  },

  callback: async (data: OAuthCallbackRequest): Promise<OAuthCallbackResponse> => {
    return api.post(endpoints.publishing.callback, data);
  },

  disconnect: async (accountId: string): Promise<{ message: string }> => {
    return api.delete(endpoints.publishing.disconnect(accountId));
  },

  listPolicies: async (): Promise<PublishingPolicy[]> => {
    return api.get(endpoints.publishing.policies);
  },

  createPolicy: async (data: CreatePublishingPolicyRequest): Promise<PublishingPolicy> => {
    return api.post(endpoints.publishing.policies, data);
  },

  updatePolicy: async (
    id: string,
    data: UpdatePublishingPolicyRequest
  ): Promise<PublishingPolicy> => {
    return api.patch(`/publishing/policies/${id}`, data);
  },

  schedule: async (data: ScheduledPostCreate): Promise<ScheduledPost> => {
    return api.post(endpoints.publishing.schedule, data);
  },

  listScheduledPosts: async (params?: {
    page?: number;
    page_size?: number;
    state?: string;
  }): Promise<ScheduledPostListResponse> => {
    const searchParams = new URLSearchParams();
    if (params?.page) searchParams.set('page', String(params.page));
    if (params?.page_size) searchParams.set('page_size', String(params.page_size));
    if (params?.state) searchParams.set('state', params.state);
    const url = `${endpoints.publishing.scheduled}${searchParams.toString() ? '?' + searchParams.toString() : ''}`;
    return api.get(url);
  },

  getScheduledPost: async (id: string): Promise<ScheduledPost> => {
    return api.get(endpoints.publishing.scheduledById(id));
  },

  approvePost: async (id: string, data?: ApproveRequest): Promise<ScheduledPost> => {
    return api.post(endpoints.publishing.approve(id), data ?? {});
  },

  cancelPost: async (id: string, data?: CancelRequest): Promise<ScheduledPost> => {
    return api.post(endpoints.publishing.cancel(id), data ?? {});
  },

  retryPost: async (id: string, data?: RetryRequest): Promise<ScheduledPost> => {
    return api.post(endpoints.publishing.retry(id), data ?? {});
  },

  reconcile: async (data?: ReconcileRequest): Promise<ReconcileResponse> => {
    return api.post(endpoints.publishing.reconcile, data ?? {});
  },

  // --- PUB-003: Publishing Schedules ---

  listSchedules: async (params?: {
    page?: number;
    page_size?: number;
    state?: PublishingScheduleState;
  }): Promise<PublishingScheduleListResponse> => {
    const searchParams = new URLSearchParams();
    if (params?.page) searchParams.set('page', String(params.page));
    if (params?.page_size) searchParams.set('page_size', String(params.page_size));
    if (params?.state) searchParams.set('state', params.state);
    const url = `${endpoints.publishing.schedules}${searchParams.toString() ? '?' + searchParams.toString() : ''}`;
    return api.get(url);
  },

  getSchedule: async (id: string): Promise<PublishingSchedule> => {
    return api.get(endpoints.publishing.scheduleById(id));
  },

  createSchedule: async (data: PublishingScheduleCreate): Promise<PublishingSchedule> => {
    return api.post(endpoints.publishing.schedules, data);
  },

  updateSchedule: async (
    id: string,
    data: PublishingScheduleUpdate
  ): Promise<PublishingSchedule> => {
    return api.patch(endpoints.publishing.scheduleById(id), data);
  },

  deleteSchedule: async (id: string): Promise<void> => {
    return api.delete(endpoints.publishing.scheduleById(id));
  },

  // --- PUB-003: Publishing Policy Rules ---

  listPolicyRules: async (policyId: string): Promise<PublishingPolicyRuleListResponse> => {
    return api.get(endpoints.publishing.policyRules(policyId));
  },

  createPolicyRule: async (
    policyId: string,
    data: PublishingPolicyRuleCreate
  ): Promise<PublishingPolicyRule> => {
    return api.post(endpoints.publishing.policyRules(policyId), data);
  },

  // --- PUB-003: Auto-publish trigger ---

  triggerAutoPublish: async (
    data: AutoPublishTriggerRequest
  ): Promise<AutoPublishTriggerResponse> => {
    return api.post(endpoints.publishing.autoPublish, data);
  },
};

// Hooks
export function useSocialAccounts() {
  return useQuery({
    queryKey: publishingKeys.accounts(),
    queryFn: () => publishingApi.listAccounts(),
    staleTime: 30000,
  });
}

export function useSocialAccount(id: string) {
  return useQuery({
    queryKey: publishingKeys.account(id),
    queryFn: () => api.get<SocialAccount>(endpoints.publishing.disconnect(id)),
    enabled: !!id,
    staleTime: 30000,
  });
}

export function useConnectSocialAccount() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (data: ConnectSocialAccountRequest) => publishingApi.connect(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: publishingKeys.accounts() });
    },
  });
}

export function useOAuthCallback() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (data: OAuthCallbackRequest) => publishingApi.callback(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: publishingKeys.accounts() });
    },
  });
}

export function useDisconnectSocialAccount() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (accountId: string) => publishingApi.disconnect(accountId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: publishingKeys.accounts() });
    },
  });
}

export function usePublishingPolicies() {
  return useQuery({
    queryKey: publishingKeys.policies(),
    queryFn: () => publishingApi.listPolicies(),
    staleTime: 30000,
  });
}

export function useCreatePublishingPolicy() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (data: CreatePublishingPolicyRequest) => publishingApi.createPolicy(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: publishingKeys.policies() });
    },
  });
}

export function useUpdatePublishingPolicy() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: UpdatePublishingPolicyRequest }) =>
      publishingApi.updatePolicy(id, data),
    onSuccess: (updatedPolicy) => {
      queryClient.invalidateQueries({ queryKey: publishingKeys.policies() });
      queryClient.invalidateQueries({ queryKey: publishingKeys.policy(updatedPolicy.id) });
    },
  });
}

// --- PUB-002: Scheduled posts hooks ---

export function useScheduledPosts(params?: { page?: number; page_size?: number; state?: string }) {
  return useQuery({
    queryKey: [
      ...publishingKeys.scheduled(),
      String(params?.page ?? 1),
      String(params?.page_size ?? 20),
      params?.state ?? '',
    ],
    queryFn: () => publishingApi.listScheduledPosts(params),
    staleTime: 30000,
  });
}

export function useScheduledPost(id: string | null) {
  return useQuery({
    queryKey: publishingKeys.scheduledById(id ?? ''),
    queryFn: () => publishingApi.getScheduledPost(id ?? ''),
    enabled: !!id,
    staleTime: 30000,
  });
}

export function useSchedulePost() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (data: ScheduledPostCreate) => publishingApi.schedule(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: publishingKeys.scheduled() });
    },
  });
}

export function useApprovePost() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ id, data }: { id: string; data?: ApproveRequest }) =>
      publishingApi.approvePost(id, data),
    onSuccess: (_, { id }) => {
      queryClient.invalidateQueries({ queryKey: publishingKeys.scheduled() });
      queryClient.invalidateQueries({ queryKey: publishingKeys.scheduledById(id) });
    },
  });
}

export function useCancelPost() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ id, data }: { id: string; data?: CancelRequest }) =>
      publishingApi.cancelPost(id, data),
    onSuccess: (_, { id }) => {
      queryClient.invalidateQueries({ queryKey: publishingKeys.scheduled() });
      queryClient.invalidateQueries({ queryKey: publishingKeys.scheduledById(id) });
    },
  });
}

export function useRetryPost() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ id, data }: { id: string; data?: RetryRequest }) =>
      publishingApi.retryPost(id, data),
    onSuccess: (_, { id }) => {
      queryClient.invalidateQueries({ queryKey: publishingKeys.scheduled() });
      queryClient.invalidateQueries({ queryKey: publishingKeys.scheduledById(id) });
    },
  });
}

export function useReconcile() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (data?: ReconcileRequest) => publishingApi.reconcile(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: publishingKeys.scheduled() });
    },
  });
}

// --- PUB-003: Publishing Schedule hooks ---

export function useSchedules(params?: {
  page?: number;
  page_size?: number;
  state?: PublishingScheduleState;
}) {
  return useQuery({
    queryKey: [
      ...publishingKeys.schedules(),
      String(params?.page ?? 1),
      String(params?.page_size ?? 20),
      params?.state ?? '',
    ],
    queryFn: () => publishingApi.listSchedules(params),
    staleTime: 30000,
  });
}

export function useSchedule(id: string | null) {
  return useQuery({
    queryKey: publishingKeys.scheduleById(id ?? ''),
    queryFn: () => publishingApi.getSchedule(id ?? ''),
    enabled: !!id,
    staleTime: 30000,
  });
}

export function useCreateSchedule() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (data: PublishingScheduleCreate) => publishingApi.createSchedule(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: publishingKeys.schedules() });
    },
  });
}

export function useUpdateSchedule() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: PublishingScheduleUpdate }) =>
      publishingApi.updateSchedule(id, data),
    onSuccess: (_, { id }) => {
      queryClient.invalidateQueries({ queryKey: publishingKeys.schedules() });
      queryClient.invalidateQueries({ queryKey: publishingKeys.scheduleById(id) });
    },
  });
}

export function useDeleteSchedule() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (id: string) => publishingApi.deleteSchedule(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: publishingKeys.schedules() });
    },
  });
}

// --- PUB-003: Publishing Policy Rule hooks ---

export function usePolicyRules(policyId: string) {
  return useQuery({
    queryKey: publishingKeys.policyRules(policyId),
    queryFn: () => publishingApi.listPolicyRules(policyId),
    enabled: !!policyId,
    staleTime: 30000,
  });
}

export function useCreatePolicyRule() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ policyId, data }: { policyId: string; data: PublishingPolicyRuleCreate }) =>
      publishingApi.createPolicyRule(policyId, data),
    onSuccess: (_, { policyId }) => {
      queryClient.invalidateQueries({ queryKey: publishingKeys.policyRules(policyId) });
    },
  });
}

// --- PUB-003: Auto-publish trigger hook ---

export function useAutoPublish() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (data: AutoPublishTriggerRequest) => publishingApi.triggerAutoPublish(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: publishingKeys.policies() });
      queryClient.invalidateQueries({ queryKey: publishingKeys.schedules() });
    },
  });
}

export default {
  useSocialAccounts,
  useSocialAccount,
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
  useSchedules,
  useSchedule,
  useCreateSchedule,
  useUpdateSchedule,
  useDeleteSchedule,
  usePolicyRules,
  useCreatePolicyRule,
  useAutoPublish,
  publishingKeys,
};
