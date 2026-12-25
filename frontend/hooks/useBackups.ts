'use client';

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { api, endpoints } from '@/lib/api';

// Types (aligned with backend schemas)
export type BackupType = 'full' | 'db_only' | 'media_only';
export type BackupStatus = 'pending' | 'running' | 'success' | 'failed' | 'cancelled' | 'verified';

export interface Backup {
  id: string;
  workspace_id: string;
  backup_type: BackupType;
  status: BackupStatus;
  started_at: string | null;
  completed_at: string | null;
  file_path: string | null;
  file_size_bytes: number | null;
  checksum: string | null;
  retention_policy_id: string | null;
  error_message: string | null;
  verified_at: string | null;
  verification_result: string | null;
  created_at: string;
  updated_at: string;
}

export interface BackupCreate {
  backup_type?: BackupType;
  description?: string | null;
}

export interface BackupListResponse {
  items: Backup[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
  has_next: boolean;
  has_prev: boolean;
}

export interface BackupStatusSummary {
  total: number;
  success: number;
  failed: number;
  pending: number;
  running: number;
  latest_success_at: string | null;
}

export interface RetentionPolicy {
  id: string;
  workspace_id: string;
  name: string;
  schedule_cron: string;
  retention_daily_count: number;
  retention_weekly_count: number;
  retention_monthly_count: number;
  retention_max_age_days: number;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface RetentionPolicyCreate {
  name: string;
  schedule_cron: string;
  retention_daily_count?: number;
  retention_weekly_count?: number;
  retention_monthly_count?: number;
  retention_max_age_days?: number;
  is_active?: boolean;
}

export interface RetentionPolicyUpdate {
  name?: string;
  schedule_cron?: string;
  retention_daily_count?: number;
  retention_weekly_count?: number;
  retention_monthly_count?: number;
  retention_max_age_days?: number;
  is_active?: boolean;
}

export interface RestoreRequest {
  backup_id: string;
  restore_media: boolean;
  restore_config: boolean;
}

export interface RestoreResponse {
  restore_id: string;
  backup_id: string;
  status: string;
  message: string;
}

export interface RestoreVerification {
  id: string;
  backup_id: string;
  restore_id: string | null;
  status: 'pending' | 'passed' | 'failed';
  details: Record<string, unknown> | null;
  error_message: string | null;
  verified_at: string | null;
  created_at: string;
}

export interface RestoreVerificationResponse {
  verification_id: string;
  restore_id: string;
  backup_id: string;
  status: string;
  checksum_verified: boolean;
  details: Record<string, unknown> | null;
  verified_at: string | null;
}

const backupKeys = {
  all: ['backups'] as const,
  list: () => [...backupKeys.all, 'list'] as const,
  detail: (id: string) => [...backupKeys.all, id] as const,
  status: () => [...backupKeys.all, 'status'] as const,
  retentionPolicies: () => [...backupKeys.all, 'retention-policies'] as const,
  retentionPolicy: (id: string) => [...backupKeys.all, 'retention-policies', id] as const,
  restoreVerifications: () => [...backupKeys.all, 'restore-verifications'] as const,
};

// API functions
const backupApi = {
  listBackups: async (params?: {
    page?: number;
    page_size?: number;
    status?: BackupStatus;
    backup_type?: BackupType;
  }): Promise<BackupListResponse> => {
    const searchParams = new URLSearchParams();
    if (params?.page) searchParams.set('page', String(params.page));
    if (params?.page_size) searchParams.set('page_size', String(params.page_size));
    if (params?.status) searchParams.set('status', params.status);
    if (params?.backup_type) searchParams.set('backup_type', params.backup_type);
    const url = `${endpoints.backups.list}${searchParams.toString() ? '?' + searchParams.toString() : ''}`;
    return api.get<BackupListResponse>(url);
  },

  createBackup: async (data: BackupCreate): Promise<Backup> => {
    return api.post<Backup>(endpoints.backups.create, data);
  },

  getBackup: async (id: string): Promise<Backup> => {
    return api.get<Backup>(endpoints.backups.get(id));
  },

  restoreBackup: async (data: RestoreRequest): Promise<RestoreResponse> => {
    return api.post<RestoreResponse>(endpoints.backups.restore(data.backup_id), data);
  },

  getBackupStatus: async (): Promise<BackupStatusSummary> => {
    return api.get<BackupStatusSummary>(endpoints.backups.status);
  },

  listRetentionPolicies: async (): Promise<RetentionPolicy[]> => {
    return api.get<RetentionPolicy[]>(endpoints.backups.retentionPolicies);
  },

  createRetentionPolicy: async (data: RetentionPolicyCreate): Promise<RetentionPolicy> => {
    return api.post<RetentionPolicy>(endpoints.backups.retentionPolicies, data);
  },

  updateRetentionPolicy: async (
    id: string,
    data: RetentionPolicyUpdate
  ): Promise<RetentionPolicy> => {
    return api.patch<RetentionPolicy>(endpoints.backups.retentionPolicyById(id), data);
  },

  deleteRetentionPolicy: async (id: string): Promise<void> => {
    return api.delete<void>(endpoints.backups.retentionPolicyById(id));
  },

  listRestoreVerifications: async (): Promise<RestoreVerificationListResponse> => {
    return api.get<RestoreVerificationListResponse>(endpoints.backups.restoreVerifications);
  },
};

// Hooks
export function useBackups(params?: {
  page?: number;
  page_size?: number;
  status?: BackupStatus;
  backup_type?: BackupType;
}) {
  return useQuery({
    queryKey: [...backupKeys.list(), String(params?.page ?? 1), String(params?.page_size ?? 20), params?.status ?? '', params?.backup_type ?? ''],
    queryFn: () => backupApi.listBackups(params),
    staleTime: 30000,
  });
}

export function useBackup(id: string | null) {
  return useQuery({
    queryKey: backupKeys.detail(id ?? ''),
    queryFn: () => backupApi.getBackup(id ?? ''),
    enabled: !!id,
    staleTime: 30000,
  });
}

export function useBackupStatus() {
  return useQuery({
    queryKey: backupKeys.status(),
    queryFn: () => backupApi.getBackupStatus(),
    staleTime: 30000,
  });
}

export function useCreateBackup() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (data: BackupCreate) => backupApi.createBackup(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: backupKeys.list() });
      queryClient.invalidateQueries({ queryKey: backupKeys.status() });
    },
  });
}

export function useRestoreBackup() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (data: RestoreRequest) => backupApi.restoreBackup(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: backupKeys.list() });
      queryClient.invalidateQueries({ queryKey: backupKeys.status() });
      queryClient.invalidateQueries({ queryKey: backupKeys.restoreVerifications() });
    },
  });
}

export function useRetentionPolicies() {
  return useQuery({
    queryKey: backupKeys.retentionPolicies(),
    queryFn: () => backupApi.listRetentionPolicies(),
    staleTime: 30000,
  });
}

export function useCreateRetentionPolicy() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (data: RetentionPolicyCreate) => backupApi.createRetentionPolicy(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: backupKeys.retentionPolicies() });
    },
  });
}

export function useUpdateRetentionPolicy() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: RetentionPolicyUpdate }) =>
      backupApi.updateRetentionPolicy(id, data),
    onSuccess: (_, { id }) => {
      queryClient.invalidateQueries({ queryKey: backupKeys.retentionPolicies() });
      queryClient.invalidateQueries({ queryKey: backupKeys.retentionPolicy(id) });
    },
  });
}

export function useDeleteRetentionPolicy() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (id: string) => backupApi.deleteRetentionPolicy(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: backupKeys.retentionPolicies() });
    },
  });
}

export function useRestoreVerifications() {
  return useQuery({
    queryKey: backupKeys.restoreVerifications(),
    queryFn: () => backupApi.listRestoreVerifications(),
    staleTime: 30000,
  });
}

export default {
  useBackups,
  useBackup,
  useBackupStatus,
  useCreateBackup,
  useRestoreBackup,
  useRetentionPolicies,
  useCreateRetentionPolicy,
  useUpdateRetentionPolicy,
  useDeleteRetentionPolicy,
  useRestoreVerifications,
  backupKeys,
};
