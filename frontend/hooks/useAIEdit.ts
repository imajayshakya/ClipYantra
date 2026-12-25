'use client';

import { useCallback, useState } from 'react';

export type AIEditOperation =
  | { operation: 'TrimRange'; start_ms: number | null; end_ms: number | null }
  | { operation: 'SplitAt'; time_ms: number }
  | { operation: 'SetAspectRatio'; aspect_ratio: '9:16' | '1:1' | '16:9' }
  | { operation: 'AddBrollCue'; time_ms: number }
  | { operation: 'AdjustAudioGain'; gain_db: number };

export function parseInstructionLocally(instruction: string): AIEditOperation | null {
  const text = instruction.trim().toLowerCase();
  
  // Anchor patterns to full instruction for strict allow-list matching
  const trimMatch = text.match(/^trim\s+(\d+(?:\.\d+)?)\s+seconds?\s+from\s+(start|end)$/);
  if (trimMatch) {
    const seconds = Number(trimMatch[1]);
    if (!Number.isFinite(seconds) || seconds <= 0 || seconds > 300) return null;
    return {
      operation: 'TrimRange',
      start_ms: trimMatch[2] === 'start' ? Math.round(seconds * 1000) : null,
      end_ms: trimMatch[2] === 'end' ? Math.round(seconds * 1000) : null,
    };
  }

  const splitMatch = text.match(/^split\s+(?:at\s+)?([0-9]+:[0-9]{2}(?::[0-9]{2})?)$/);
  if (splitMatch) {
    const parts = splitMatch[1].split(':').map(Number);
    if (parts.some(part => !Number.isFinite(part))) return null;
    if (parts.length === 2 && parts[1] >= 60) return null;
    if (parts.length === 3 && (parts[1] >= 60 || parts[2] >= 60)) return null;
    const timeMs = parts.length === 2
      ? (parts[0] * 60 + parts[1]) * 1000
      : (parts[0] * 3600 + parts[1] * 60 + parts[2]) * 1000;
    return { operation: 'SplitAt', time_ms: timeMs };
  }

  const aspectMatch = text.match(/^(?:set\s+)?aspect\s+ratio\s+(?:to\s+)?(9:16|1:1|16:9)$/);
  if (aspectMatch) return { operation: 'SetAspectRatio', aspect_ratio: aspectMatch[1] as '9:16' | '1:1' | '16:9' };

  const brollMatch = text.match(/^add\s+b[- ]?roll\s+(?:at\s+)?([0-9]+:[0-9]{2}(?::[0-9]{2})?)$/);
  if (brollMatch) {
    const parts = brollMatch[1].split(':').map(Number);
    if (parts.some(part => !Number.isFinite(part))) return null;
    if (parts.length === 2 && parts[1] >= 60) return null;
    if (parts.length === 3 && (parts[1] >= 60 || parts[2] >= 60)) return null;
    const timeMs = parts.length === 2
      ? (parts[0] * 60 + parts[1]) * 1000
      : (parts[0] * 3600 + parts[1] * 60 + parts[2]) * 1000;
    return { operation: 'AddBrollCue', time_ms: timeMs };
  }

  const gainMatch = text.match(/^(?:adjust|set)\s+audio\s+gain\s+(?:by\s+)?([+-]?\d+(?:\.\d+)?)\s*d[bB]$/);
  if (gainMatch) {
    const gainDb = Number(gainMatch[1]);
    if (!Number.isFinite(gainDb) || gainDb < -24 || gainDb > 12) return null;
    return { operation: 'AdjustAudioGain', gain_db: gainDb };
  }

  return null;
}

export function useAIEdit() {
  const [operation, setOperation] = useState<AIEditOperation | null>(null);
  const [history, setHistory] = useState<AIEditOperation[]>([]);
  const [error, setError] = useState<string | null>(null);

  const parseInstruction = useCallback((instruction: string) => {
    try {
      const parsed = parseInstructionLocally(instruction);
      if (!parsed) throw new Error('Instruction is not in the allow-listed operation set');
      setOperation(parsed);
      setError(null);
      return parsed;
    } catch (parseError) {
      setOperation(null);
      setError(parseError instanceof Error ? parseError.message : 'Unable to parse instruction');
      return null;
    }
  }, []);

  const confirmAndApply = useCallback(() => {
    if (!operation) return null;
    setHistory(prev => [...prev, operation]);
    setOperation(null);
    return operation;
  }, [operation]);

  const cancel = useCallback(() => setOperation(null), []);

  return { operation, history, error, parseInstruction, confirmAndApply, cancel };
}
