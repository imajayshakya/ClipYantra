'use client';

import React, { useState, useMemo } from 'react';
import { useAIEdit } from '@/hooks/useAIEdit';
import type { TimelineClip } from '@/types/draft';

interface AIEditPanelProps {
  onApply: (operation: unknown) => void;
  liveProviderEnabled?: boolean;
  selectedClip?: TimelineClip | null;
  timelineDuration?: number;
}

export function AIEditPanel({ 
  onApply, 
  liveProviderEnabled = false,
  selectedClip,
  timelineDuration = 60,
}: AIEditPanelProps) {
  const [instruction, setInstruction] = useState('');
  const aiEdit = useAIEdit();

  const handlePreview = () => {
    if (liveProviderEnabled) {
      aiEdit.parseInstruction(instruction);
      return;
    }
    aiEdit.parseInstruction(instruction);
  };

  const handleApply = () => {
    const operation = aiEdit.confirmAndApply();
    if (operation) onApply(operation);
  };

  const handleCancel = () => {
    aiEdit.cancel();
  };

  // Generate before/after preview based on operation type
  const previewData = useMemo(() => {
    if (!aiEdit.operation) return null;
    
    const op = aiEdit.operation as {
      operation: string;
      start_ms?: number | null;
      end_ms?: number | null;
      time_ms?: number;
      aspect_ratio?: '9:16' | '1:1' | '16:9';
      gain_db?: number;
    };

    const before = selectedClip ? {
      start_time: selectedClip.start_time,
      end_time: selectedClip.end_time,
      source_start_time: selectedClip.source_start_time,
      source_end_time: selectedClip.source_end_time,
      aspect_ratio: '16:9', // default, would come from draft metadata
      volume: selectedClip.volume,
    } : {
      start_time: 0,
      end_time: timelineDuration,
      source_start_time: 0,
      source_end_time: timelineDuration,
      aspect_ratio: '16:9',
      volume: 1,
    };

    let after = { ...before };

    switch (op.operation) {
      case 'TrimRange':
        if (op.start_ms !== null && op.start_ms !== undefined) {
          after.start_time = before.start_time + op.start_ms / 1000;
        }
        if (op.end_ms !== null && op.end_ms !== undefined) {
          after.end_time = before.end_time - op.end_ms / 1000;
        }
        after.source_start_time = before.source_start_time + (after.start_time - before.start_time);
        after.source_end_time = before.source_end_time - (before.end_time - after.end_time);
        break;
      case 'SplitAt':
        if (op.time_ms !== undefined) {
          after.end_time = op.time_ms / 1000;
          after.source_end_time = before.source_start_time + (after.end_time - before.start_time);
        }
        break;
      case 'SetAspectRatio':
        after.aspect_ratio = op.aspect_ratio ?? before.aspect_ratio;
        break;
      case 'AdjustAudioGain':
        after.volume = Math.max(0, Math.min(2, before.volume * Math.pow(10, (op.gain_db ?? 0) / 20)));
        break;
      case 'AddBrollCue':
        // B-roll cue adds a new clip, preview shows the cue placement
        break;
    }

    return { before, after, operation: op.operation };
  }, [aiEdit.operation, selectedClip, timelineDuration]);

  return (
    <div className="ai-edit-panel" role="region" aria-label="AI Edit">
      <label htmlFor="ai-edit-instruction">Natural-language edit</label>
      <textarea
        id="ai-edit-instruction"
        value={instruction}
        onChange={event => setInstruction(event.target.value)}
        placeholder="e.g. trim 2 seconds from start"
        rows={3}
      />
      {!liveProviderEnabled && (
        <p role="status" className="ai-edit-provider-status">
          Deterministic preview only; live AI provider calls are disabled.
        </p>
      )}
      {aiEdit.error && <p role="alert">{aiEdit.error}</p>}
      <div className="ai-edit-actions">
        <button type="button" onClick={handlePreview}>Preview operation</button>
        <button type="button" onClick={handleApply} disabled={!aiEdit.operation}>Confirm & apply</button>
        <button type="button" onClick={handleCancel} disabled={!aiEdit.operation}>Cancel</button>
      </div>
      {aiEdit.operation && previewData && (
        <div data-testid="ai-edit-operation-preview" role="region" aria-label="Operation preview">
          <div className="preview-comparison">
            <div className="preview-before">
              <strong>Before</strong>
              <pre>{JSON.stringify(previewData.before, null, 2)}</pre>
            </div>
            <div className="preview-after">
              <strong>After</strong>
              <pre>{JSON.stringify(previewData.after, null, 2)}</pre>
            </div>
          </div>
          <p className="preview-summary">
            Operation: <strong>{previewData.operation}</strong>
          </p>
        </div>
      )}
      {aiEdit.history.length > 0 && (
        <div aria-label="AI edit history">
          {aiEdit.history.map((operation, index) => (
            <div key={index}>{operation.operation}</div>
          ))}
        </div>
      )}
    </div>
  );
}
