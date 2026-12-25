'use client';

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useEffect, useRef, useState, useCallback } from 'react';
import { api } from '@/lib/api';

// Types matching backend schemas
export interface StoryGenerationRequest {
  template_id: string;
  candidate_media_asset_ids: string[];
  provider?: string;
  model?: string;
  custom_instructions?: string;
}

export interface StoryGenerationResponse {
  job_id: string;
  status: string;
  message: string;
  sse_url: string;
}

export interface StoryGenerationStatusResponse {
  type: 'progress' | 'complete' | 'error';
  job_id: string;
  status: string;
  stage: string;
  progress: number;
  error?: string;
  generation_id?: string;
}

export interface StoryRegenerateRequest extends StoryGenerationRequest {
  previous_generation_id?: string;
}

export interface GenerationStage {
  id: string;
  label: string;
  description: string;
}

export const GENERATION_STAGES: GenerationStage[] = [
  {
    id: 'load_context',
    label: 'Loading Context',
    description: 'Assembling candidates, transcript, and keyframes',
  },
  {
    id: 'generate_spec',
    label: 'Generating Story Spec',
    description: 'Calling AI provider to generate story structure',
  },
  {
    id: 'validate_output',
    label: 'Validating Output',
    description: 'Checking beats, characters, and evidence grounding',
  },
  {
    id: 'persist_results',
    label: 'Saving Results',
    description: 'Persisting beats, characters, and generation record',
  },
];

// API functions
const generationApi = {
  generate: async (
    storyId: string,
    data: StoryGenerationRequest
  ): Promise<StoryGenerationResponse> => {
    return api.post(`/stories/${storyId}/generate`, data);
  },

  regenerate: async (
    storyId: string,
    data: StoryRegenerateRequest
  ): Promise<StoryGenerationResponse> => {
    return api.post(`/stories/${storyId}/regenerate`, data);
  },

  getStatus: async (storyId: string): Promise<StoryGeneration[]> => {
    return api.get(`/stories/${storyId}/generations`);
  },
};

// Types from useStory.ts (re-exported for convenience)
export interface StoryGeneration {
  id: string;
  story_id: string;
  provider: string;
  model: string;
  prompt_version: string;
  input_payload: Record<string, unknown>;
  output_payload?: Record<string, unknown>;
  status: 'pending' | 'running' | 'completed' | 'failed';
  error_message?: string;
  tokens_used?: number;
  cost_usd?: number;
  started_at?: string;
  completed_at?: string;
  created_at: string;
}

/**
 * Hook to trigger story generation
 */
export function useGenerateStory() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ storyId, data }: { storyId: string; data: StoryGenerationRequest }) =>
      generationApi.generate(storyId, data),
    onSuccess: (response, { storyId }) => {
      // Invalidate generations and story detail to refetch
      queryClient.invalidateQueries({ queryKey: ['stories', 'detail', storyId, 'generations'] });
      queryClient.invalidateQueries({ queryKey: ['stories', 'detail', storyId] });
    },
  });
}

/**
 * Hook to trigger story regeneration
 */
export function useRegenerateStory() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ storyId, data }: { storyId: string; data: StoryRegenerateRequest }) =>
      generationApi.regenerate(storyId, data),
    onSuccess: (response, { storyId }) => {
      queryClient.invalidateQueries({ queryKey: ['stories', 'detail', storyId, 'generations'] });
      queryClient.invalidateQueries({ queryKey: ['stories', 'detail', storyId] });
    },
  });
}

/**
 * Hook to poll generation status via SSE
 * Returns the latest SSE event and connection status
 */
export function useStoryGenerationStatus(
  storyId: string,
  jobId: string | null,
  enabled: boolean = true
) {
  const [latestEvent, setLatestEvent] = useState<StoryGenerationStatusResponse | null>(null);
  const [isConnected, setIsConnected] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const eventSourceRef = useRef<EventSource | null>(null);
  const enabledRef = useRef(enabled);
  const storyIdRef = useRef(storyId);
  const jobIdRef = useRef(jobId);

  // Keep refs in sync
  useEffect(() => {
    enabledRef.current = enabled;
  }, [enabled]);

  useEffect(() => {
    storyIdRef.current = storyId;
  }, [storyId]);

  useEffect(() => {
    jobIdRef.current = jobId;
  }, [jobId]);

  const connect = useCallback(() => {
    if (!enabledRef.current || !jobIdRef.current) return;

    const sseUrl = `/api/stories/${storyIdRef.current}/generation?job_id=${jobIdRef.current}`;

    // Close existing connection
    if (eventSourceRef.current) {
      eventSourceRef.current.close();
    }

    try {
      const eventSource = new EventSource(sseUrl);
      eventSourceRef.current = eventSource;

      eventSource.onopen = () => {
        setIsConnected(true);
        setError(null);
      };

      eventSource.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data) as StoryGenerationStatusResponse;
          setLatestEvent(data);

          // Close connection on completion or error
          if (data.type === 'complete' || data.type === 'error') {
            eventSource.close();
            setIsConnected(false);
          }
        } catch (err) {
          console.error('Failed to parse SSE message:', err);
        }
      };

      eventSource.onerror = () => {
        setIsConnected(false);
        setError('Connection lost. Retrying...');
        // EventSource automatically reconnects
      };
    } catch (err) {
      setError('Failed to establish SSE connection');
      setIsConnected(false);
    }
  }, []);

  const disconnect = useCallback(() => {
    if (eventSourceRef.current) {
      eventSourceRef.current.close();
      eventSourceRef.current = null;
      setIsConnected(false);
    }
  }, []);

  // Connect/disconnect based on enabled and jobId
  useEffect(() => {
    if (enabledRef.current && jobIdRef.current) {
      connect();
    } else {
      disconnect();
    }

    return () => {
      disconnect();
    };
  }, [enabled, jobId, connect, disconnect]);

  return {
    latestEvent,
    isConnected,
    error,
    connect,
    disconnect,
  };
}

/**
 * Hook to fetch generation history for a story
 */
export function useStoryGenerations(storyId: string) {
  return useQuery({
    queryKey: ['stories', 'detail', storyId, 'generations'],
    queryFn: () => generationApi.getStatus(storyId),
    enabled: !!storyId,
    staleTime: 30000,
  });
}
