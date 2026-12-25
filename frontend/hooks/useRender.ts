'use client';

import { useState, useCallback, useEffect, useRef } from 'react';
import { api, endpoints } from '@/lib/api';
import type {
  Render,
  RenderCreate,
  RenderListResponse,
  RenderVariantDetail,
  RenderStatus,
} from '@/types/render';

const POLL_INTERVAL_MS = 3000;
const MAX_POLL_ATTEMPTS = 120; // up to 6 minutes

export function useRender(draftId: string | null) {
  const [render, setRender] = useState<Render | null>(null);
  const [variants, setVariants] = useState<RenderVariantDetail[]>([]);
  const [status, setStatus] = useState<RenderStatus>('queued');
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const pollIntervalRef = useRef<NodeJS.Timeout | null>(null);
  const pollAttemptsRef = useRef(0);

  const clearPoll = useCallback(() => {
    if (pollIntervalRef.current) {
      clearInterval(pollIntervalRef.current);
      pollIntervalRef.current = null;
    }
    pollAttemptsRef.current = 0;
  }, []);

  // Fetch render list for a draft
  const fetchRenders = useCallback(async (): Promise<RenderListResponse> => {
    if (!draftId) throw new Error('No draft ID');
    setIsLoading(true);
    setError(null);
    try {
      const response = await api.get<RenderListResponse>(endpoints.renders.listForDraft(draftId));
      return response;
    } catch (err: any) {
      const message = err.response?.data?.message || err.message || 'Failed to fetch renders';
      setError(message);
      throw err;
    } finally {
      setIsLoading(false);
    }
  }, [draftId]);

  // Create a render job for a variant
  const createRender = useCallback(
    async (variant: string, outputDir?: string | null) => {
      if (!draftId) throw new Error('No draft ID');
      setIsLoading(true);
      setError(null);
      try {
        const payload: RenderCreate = { variant, output_dir: outputDir ?? null };
        const response = await api.post<Render>(endpoints.renders.create(draftId), payload);
        setRender(response);
        setStatus((response.status as RenderStatus) || 'queued');
        clearPoll();
        startPolling(response.id);
        return response;
      } catch (err: any) {
        const message = err.response?.data?.message || err.message || 'Failed to create render';
        setError(message);
        throw err;
      } finally {
        setIsLoading(false);
      }
    },
    [draftId, clearPoll]
  );

  // Fetch variants for a render
  const fetchVariants = useCallback(async (renderId: string): Promise<RenderVariantDetail[]> => {
    try {
      const response = await api.get<RenderVariantDetail[]>(endpoints.renders.variants(renderId));
      setVariants(response);
      return response;
    } catch (err: any) {
      const message = err.response?.data?.message || err.message || 'Failed to fetch variants';
      setError(message);
      throw err;
    }
  }, []);

  // Start polling a render until it reaches a terminal state
  const startPolling = useCallback(
    (renderId: string) => {
      clearPoll();
      pollAttemptsRef.current = 0;

      const poll = async () => {
        try {
          const response = await api.get<Render>(endpoints.renders.get(renderId));
          setRender(response);
          const newStatus = (response.status as RenderStatus) || 'queued';
          setStatus(newStatus);

          if (newStatus === 'ready' || newStatus === 'failed' || newStatus === 'cancelled') {
            clearPoll();
            if (newStatus === 'ready') {
              await fetchVariants(renderId);
            }
            return;
          }

          pollAttemptsRef.current += 1;
          if (pollAttemptsRef.current >= MAX_POLL_ATTEMPTS) {
            clearPoll();
            setError('Render job timed out');
            return;
          }
        } catch (err: any) {
          // If render no longer exists, stop polling
          if (err.response?.status === 404) {
            clearPoll();
            setError('Render not found');
            return;
          }
          // Continue polling on transient errors
        }
      };

      pollIntervalRef.current = setInterval(poll, POLL_INTERVAL_MS);
      // Run immediately once
      poll();
    },
    [clearPoll, fetchVariants]
  );

  // Stop polling on unmount
  useEffect(() => {
    return () => clearPoll();
  }, [clearPoll]);

  const allVariantsValidated = variants.length > 0 && variants.every((v) => v.validation_passed);
  const anyVariantFailed = variants.length > 0 && variants.some((v) => !v.validation_passed);

  return {
    // State
    render,
    variants,
    status,
    isLoading,
    error,
    allVariantsValidated,
    anyVariantFailed,
    // Actions
    fetchRenders,
    createRender,
    fetchVariants,
    startPolling,
    clearPoll,
  };
}

export type UseRenderReturn = ReturnType<typeof useRender>;
