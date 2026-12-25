'use client';

import { useCallback, useEffect, useState } from 'react';
import type { ClipCrop } from '@/types/draft';

type InspectorPreviewUpdate = Record<string, unknown>;

interface UseInspectorSyncOptions {
  clipId: string | null;
  onPreviewUpdate: (clipId: string, updates: InspectorPreviewUpdate) => void;
  onApply: (clipId: string, updates: InspectorPreviewUpdate) => void;
  onCancel?: () => void;
}

export function useInspectorSync({
  clipId,
  onPreviewUpdate,
  onApply,
  onCancel,
}: UseInspectorSyncOptions) {
  const [pendingUpdates, setPendingUpdates] = useState<InspectorPreviewUpdate>({});

  useEffect(() => {
    setPendingUpdates({});
  }, [clipId]);

  const previewUpdate = useCallback(
    (updates: InspectorPreviewUpdate) => {
      setPendingUpdates(prev => ({ ...prev, ...updates }));
      if (clipId) onPreviewUpdate(clipId, updates);
    },
    [clipId, onPreviewUpdate],
  );

  const previewCrop = useCallback(
    (crop: ClipCrop) => previewUpdate({ crop }),
    [previewUpdate],
  );

  const previewCaption = useCallback(
    (caption: { text: string; startTime: number; endTime: number }) =>
      previewUpdate({ caption }),
    [previewUpdate],
  );

  const previewAudio = useCallback(
    (audio: Record<string, unknown>) => previewUpdate({ audio }),
    [previewUpdate],
  );

  const previewBrand = useCallback(
    (brand: Record<string, unknown>) => previewUpdate({ brand }),
    [previewUpdate],
  );

  const apply = useCallback(() => {
    if (clipId && Object.keys(pendingUpdates).length > 0) {
      onApply(clipId, pendingUpdates);
    }
    setPendingUpdates({});
  }, [clipId, pendingUpdates, onApply]);

  const cancel = useCallback(() => {
    setPendingUpdates({});
    onCancel?.();
  }, [onCancel]);

  const validateLufs = useCallback(
    (value: number) => [-14, -16, -24].includes(value),
    [],
  );

  return {
    pendingUpdates,
    isPending: Object.keys(pendingUpdates).length > 0,
    previewUpdate,
    previewCrop,
    previewCaption,
    previewAudio,
    previewBrand,
    apply,
    cancel,
    validateLufs,
  };
}
