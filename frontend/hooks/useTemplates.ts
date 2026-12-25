'use client';

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { api } from '@/lib/api';

// Types
export interface StoryTemplate {
  id: string;
  workspace_id?: string;
  name: string;
  description?: string;
  category?: string;
  structure: Record<string, unknown>;
  default_characters: Array<Record<string, unknown>>;
  default_beats: Array<Record<string, unknown>>;
  is_public: boolean;
  is_system: boolean;
  created_at: string;
  updated_at: string;
}

export interface CreateTemplateRequest {
  workspace_id?: string;
  name: string;
  description?: string;
  category?: string;
  structure: Record<string, unknown>;
  default_characters: Array<Record<string, unknown>>;
  default_beats: Array<Record<string, unknown>>;
  is_public?: boolean;
}

export interface UpdateTemplateRequest {
  name?: string;
  description?: string;
  category?: string;
  structure?: Record<string, unknown>;
  default_characters?: Array<Record<string, unknown>>;
  default_beats?: Array<Record<string, unknown>>;
  is_public?: boolean;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
  has_next: boolean;
  has_prev: boolean;
}

export interface TemplateListParams {
  page?: number;
  page_size?: number;
  workspace_id?: string;
  category?: string;
  is_public?: boolean;
  is_system?: boolean;
}

// Query keys
export const templateKeys = {
  all: ['templates'] as const,
  lists: () => [...templateKeys.all, 'list'] as const,
  list: (params: TemplateListParams) => [...templateKeys.lists(), params] as const,
  details: () => [...templateKeys.all, 'detail'] as const,
  detail: (id: string) => [...templateKeys.details(), id] as const,
};

// API functions
const templateApi = {
  list: async (params: TemplateListParams): Promise<PaginatedResponse<StoryTemplate>> => {
    const searchParams = new URLSearchParams();
    if (params.page) searchParams.set('page', params.page.toString());
    if (params.page_size) searchParams.set('page_size', params.page_size.toString());
    if (params.workspace_id) searchParams.set('workspace_id', params.workspace_id);
    if (params.category) searchParams.set('category', params.category);
    if (params.is_public !== undefined) searchParams.set('is_public', params.is_public.toString());
    if (params.is_system !== undefined) searchParams.set('is_system', params.is_system.toString());

    return api.get(`/story-templates?${searchParams.toString()}`);
  },

  get: async (id: string): Promise<StoryTemplate> => {
    return api.get(`/story-templates/${id}`);
  },

  create: async (data: CreateTemplateRequest): Promise<StoryTemplate> => {
    return api.post('/story-templates', data);
  },

  update: async (id: string, data: UpdateTemplateRequest): Promise<StoryTemplate> => {
    return api.patch(`/story-templates/${id}`, data);
  },

  delete: async (id: string): Promise<{ message: string }> => {
    return api.delete(`/story-templates/${id}`);
  },
};

// Hooks
export function useTemplates(params: TemplateListParams = {}) {
  return useQuery({
    queryKey: templateKeys.list(params),
    queryFn: () => templateApi.list(params),
    staleTime: 60000, // Templates change less frequently
  });
}

export function useTemplate(id: string) {
  return useQuery({
    queryKey: templateKeys.detail(id),
    queryFn: () => templateApi.get(id),
    enabled: !!id,
    staleTime: 60000,
  });
}

export function useSystemTemplates() {
  return useQuery({
    queryKey: templateKeys.list({ is_system: true }),
    queryFn: () => templateApi.list({ is_system: true }),
    staleTime: 300000, // System templates rarely change
  });
}

export function useWorkspaceTemplates(workspaceId: string) {
  return useQuery({
    queryKey: templateKeys.list({ workspace_id: workspaceId }),
    queryFn: () => templateApi.list({ workspace_id: workspaceId }),
    enabled: !!workspaceId,
    staleTime: 30000,
  });
}

export function useCreateTemplate() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (data: CreateTemplateRequest) => templateApi.create(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: templateKeys.lists() });
    },
  });
}

export function useUpdateTemplate() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: UpdateTemplateRequest }) =>
      templateApi.update(id, data),
    onSuccess: (updatedTemplate) => {
      queryClient.setQueryData(templateKeys.detail(updatedTemplate.id), updatedTemplate);
      queryClient.invalidateQueries({ queryKey: templateKeys.lists() });
    },
  });
}

export function useDeleteTemplate() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (id: string) => templateApi.delete(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: templateKeys.lists() });
    },
  });
}
