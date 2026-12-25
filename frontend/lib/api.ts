import axios from 'axios';
import { getAccessToken, setAccessToken, clearTokens } from '@/store/user-store';

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

// Cast axios to any to access the create method due to axios 1.x type issues
const axiosAny = axios as any;

class ApiClient {
  private client: ReturnType<typeof axiosAny.create>;

  constructor() {
    this.client = axiosAny.create({
      baseURL: API_URL,
      timeout: 30000,
      headers: {
        'Content-Type': 'application/json',
      },
      withCredentials: true,
    });

    this.setupInterceptors();
  }

  private setupInterceptors() {
    // Request interceptor - add auth token
    this.client.interceptors.request.use(
      (config: any) => {
        const token = getAccessToken();
        if (token && config.headers) {
          config.headers.Authorization = `Bearer ${token}`;
        }
        return config;
      },
      (error: unknown) => Promise.reject(error)
    );

    // Response interceptor - handle token refresh
    this.client.interceptors.response.use(
      (response: any) => response,
      async (error: any) => {
        const originalRequest = error.config as any & { _retry?: boolean };

        if (error.response?.status === 401 && !originalRequest._retry) {
          originalRequest._retry = true;

          try {
            const refreshToken = getAccessToken(); // In real app, get from secure storage
            if (refreshToken) {
              const response = (await axiosAny.post(`${API_URL}/auth/refresh`, {
                refresh_token: refreshToken,
              })) as { data: { access_token: string } };
              const { access_token } = response.data;
              setAccessToken(access_token);
              if (originalRequest.headers) {
                originalRequest.headers.Authorization = `Bearer ${access_token}`;
              }
              return this.client(originalRequest);
            }
          } catch (refreshError) {
            clearTokens();
            if (typeof window !== 'undefined') {
              window.location.href = '/login';
            }
            return Promise.reject(refreshError);
          }
        }

        return Promise.reject(error);
      }
    );
  }

  // Generic request methods
  async get<T>(url: string, config?: any) {
    const response = await this.client.get(url, config);
    return response.data as T;
  }

  async post<T>(url: string, data?: unknown, config?: any) {
    const response = await this.client.post(url, data, config);
    return response.data as T;
  }

  async put<T>(url: string, data?: unknown, config?: any) {
    const response = await this.client.put(url, data, config);
    return response.data as T;
  }

  async patch<T>(url: string, data?: unknown, config?: any) {
    const response = await this.client.patch(url, data, config);
    return response.data as T;
  }

  async delete<T>(url: string, config?: any) {
    const response = await this.client.delete(url, config);
    return response.data as T;
  }

  // Upload with progress
  async upload<T>(url: string, formData: FormData, onProgress?: (progress: number) => void) {
    const response = await this.client.post(url, formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
      onUploadProgress: (progressEvent: any) => {
        if (progressEvent.total && onProgress) {
          const progress = Math.round((progressEvent.loaded * 100) / progressEvent.total);
          onProgress(progress);
        }
      },
    });
    return response.data as T;
  }

  // Health check
  async healthCheck() {
    return this.get<{ status: string; timestamp: string }>('/health');
  }
}

export const api = new ApiClient();

// API endpoint helpers
export const endpoints = {
  auth: {
    login: '/auth/login',
    register: '/auth/register',
    logout: '/auth/logout',
    refresh: '/auth/refresh',
    me: '/auth/me',
    forgotPassword: '/auth/forgot-password',
    resetPassword: '/auth/reset-password',
  },
  projects: {
    list: '/projects',
    create: '/projects',
    get: (id: string) => `/projects/${id}`,
    update: (id: string) => `/projects/${id}`,
    delete: (id: string) => `/projects/${id}`,
    clips: (id: string) => `/projects/${id}/clips`,
    export: (id: string) => `/projects/${id}/export`,
  },
  clips: {
    list: '/clips',
    get: (id: string) => `/clips/${id}`,
    update: (id: string) => `/clips/${id}`,
    delete: (id: string) => `/clips/${id}`,
    download: (id: string) => `/clips/${id}/download`,
  },
  media: {
    upload: '/media/upload',
    get: (id: string) => `/media/${id}`,
    delete: (id: string) => `/media/${id}`,
  },
  transcripts: {
    get: (id: string) => `/transcripts/${id}`,
    update: (id: string) => `/transcripts/${id}`,
    fallbackPolicy: (mediaAssetId: string) =>
      `/media-assets/${mediaAssetId}/transcription-fallback-policy`,
    fallbackHistory: (transcriptId: string) => `/transcripts/${transcriptId}/fallback-history`,
  },
  users: {
    profile: '/users/profile',
    update: '/users/profile',
    settings: '/users/settings',
    sessions: '/users/sessions',
    preferences: '/user/preferences',
  },
  providers: {
    evaluation: '/providers/evaluation',
    evaluationHealth: '/providers/evaluation/health',
    capability: (providerId: string) => `/providers/evaluation/${providerId}/capabilities`,
    health: (providerId: string) => `/providers/evaluation/${providerId}/health`,
  },
  renders: {
    create: (draftId: string) => `/drafts/${draftId}/render`,
    get: (renderId: string) => `/drafts/renders/${renderId}`,
    variants: (renderId: string) => `/drafts/renders/${renderId}/variants`,
    listForDraft: (draftId: string) => `/drafts/${draftId}/renders`,
  },
  teams: {
    list: '/teams',
    create: '/teams',
    get: (id: string) => `/teams/${id}`,
    update: (id: string) => `/teams/${id}`,
    members: (id: string) => `/teams/${id}/members`,
  },
  billing: {
    plans: '/billing/plans',
    subscription: '/billing/subscription',
    invoices: '/billing/invoices',
    checkout: '/billing/checkout',
  },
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
  backups: {
    list: '/backups',
    create: '/backups',
    get: (id: string) => `/backups/${id}`,
    restore: (id: string) => `/backups/${id}/restore`,
    status: '/backups/status',
    retentionPolicies: '/backup-retention-policies',
    retentionPolicyById: (id: string) => `/backup-retention-policies/${id}`,
    restoreVerifications: '/backup-restore-verifications',
  },
} as const;
