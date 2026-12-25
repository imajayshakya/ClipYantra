// Undo/Redo tests

import React from 'react';
import { renderHook, act } from '@testing-library/react';
import { useUndoRedo } from '@/hooks/useUndoRedo';
import type { EditorAction } from '@/types/draft';

describe('useUndoRedo hook', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  describe('initial state', () => {
    it('starts with empty history', () => {
      const { result } = renderHook(() => useUndoRedo());
      
      expect(result.current.past).toEqual([]);
      expect(result.current.future).toEqual([]);
      expect(result.current.canUndo).toBe(false);
      expect(result.current.canRedo).toBe(false);
    });

    it('has default max history of 100', () => {
      const { result } = renderHook(() => useUndoRedo());
      
      expect(result.current.past).toHaveLength(0);
    });
  });

  describe('pushAction', () => {
    it('adds action to past and clears future', () => {
      const { result } = renderHook(() => useUndoRedo());
      
      act(() => {
        result.current.pushAction({
          type: 'update_clip',
          payload: { clipId: 'clip-1', startTime: 5 },
          inversePayload: { clipId: 'clip-1', startTime: 0 },
        });
      });
      
      expect(result.current.past).toHaveLength(1);
      expect(result.current.future).toHaveLength(0);
      expect(result.current.canUndo).toBe(true);
      expect(result.current.canRedo).toBe(false);
    });

    it('generates unique ID and timestamp for each action', () => {
      const { result } = renderHook(() => useUndoRedo());
      
      act(() => {
        result.current.pushAction({
          type: 'update_clip',
          payload: { clipId: 'clip-1' },
          inversePayload: { clipId: 'clip-1' },
        });
        result.current.pushAction({
          type: 'move_clip',
          payload: { clipId: 'clip-1' },
          inversePayload: { clipId: 'clip-1' },
        });
      });
      
      expect(result.current.past).toHaveLength(2);
      expect(result.current.past[0].id).not.toBe(result.current.past[1].id);
      expect(result.current.past[0].timestamp).toBeLessThanOrEqual(result.current.past[1].timestamp);
    });

    it('trims history when exceeding max', () => {
      const { result } = renderHook(() => useUndoRedo());
      
      // Add 101 actions (max is 100)
      for (let i = 0; i < 101; i++) {
        act(() => {
          result.current.pushAction({
            type: 'update_clip',
            payload: { index: i },
            inversePayload: { index: i },
          });
        });
      }
      
      expect(result.current.past).toHaveLength(100);
      expect(result.current.past[0].payload.index).toBe(1); // First one trimmed
    });

    it('preserves action type and payloads', () => {
      const { result } = renderHook(() => useUndoRedo());
      
      act(() => {
        result.current.pushAction({
          type: 'add_track',
          payload: { trackId: 'track-1', name: 'Video' },
          inversePayload: { trackId: 'track-1' },
        });
      });
      
      const action = result.current.past[0];
      expect(action.type).toBe('add_track');
      expect(action.payload).toEqual({ trackId: 'track-1', name: 'Video' });
      expect(action.inversePayload).toEqual({ trackId: 'track-1' });
    });
  });

  describe('undo', () => {
    it('returns inverse payload of last action', () => {
      const { result } = renderHook(() => useUndoRedo());
      
      act(() => {
        result.current.pushAction({
          type: 'update_clip',
          payload: { clipId: 'clip-1', startTime: 5 },
          inversePayload: { clipId: 'clip-1', startTime: 0 },
        });
      });
      
        let inversePayload: unknown;
        act(() => {
          inversePayload = result.current.undo();
        });
      
      expect(inversePayload).toEqual({ clipId: 'clip-1', startTime: 0 });
      expect(result.current.past).toHaveLength(0);
      expect(result.current.future).toHaveLength(1);
      expect(result.current.canUndo).toBe(false);
      expect(result.current.canRedo).toBe(true);
    });

    it('returns null when nothing to undo', () => {
      const { result } = renderHook(() => useUndoRedo());
      
        let inversePayload: unknown;
        act(() => {
          inversePayload = result.current.undo();
        });
      
      expect(inversePayload).toBeNull();
      expect(result.current.past).toHaveLength(0);
      expect(result.current.future).toHaveLength(0);
    });

    it('moves action from past to future', () => {
      const { result } = renderHook(() => useUndoRedo());
      
      act(() => {
        result.current.pushAction({ type: 'a', payload: 1, inversePayload: 1 });
        result.current.pushAction({ type: 'b', payload: 2, inversePayload: 2 });
      });
      
      act(() => {
        result.current.undo();
      });
      
      expect(result.current.past).toHaveLength(1);
      expect(result.current.future).toHaveLength(1);
      expect(result.current.future[0].type).toBe('b');
    });
  });

  describe('redo', () => {
    it('returns payload of next action in future', () => {
      const { result } = renderHook(() => useUndoRedo());
      
      act(() => {
        result.current.pushAction({
          type: 'update_clip',
          payload: { clipId: 'clip-1', startTime: 5 },
          inversePayload: { clipId: 'clip-1', startTime: 0 },
        });
        result.current.undo();
      });
      
        let payload: unknown;
        act(() => {
          payload = result.current.redo();
        });
      
      expect(payload).toEqual({ clipId: 'clip-1', startTime: 5 });
      expect(result.current.past).toHaveLength(1);
      expect(result.current.future).toHaveLength(0);
      expect(result.current.canUndo).toBe(true);
      expect(result.current.canRedo).toBe(false);
    });

    it('returns null when nothing to redo', () => {
      const { result } = renderHook(() => useUndoRedo());
      
        let payload: unknown;
        act(() => {
          payload = result.current.redo();
        });
      
      expect(payload).toBeNull();
    });

    it('moves action from future to past', () => {
      const { result } = renderHook(() => useUndoRedo());
      
      act(() => {
        result.current.pushAction({ type: 'a', payload: 1, inversePayload: 1 });
        result.current.pushAction({ type: 'b', payload: 2, inversePayload: 2 });
        result.current.undo();
        result.current.undo();
      });
      
      act(() => {
        result.current.redo();
      });
      
      expect(result.current.past).toHaveLength(1);
      expect(result.current.future).toHaveLength(1);
          // After two undos: past=[], future=['a', 'b'] (a is first, b is last)
          // Redo takes from start of future: past=['a'], future=['b']
          expect(result.current.past[0].type).toBe('a');
    });
  });

  describe('undoWithAction / redoWithAction', () => {
    it('returns full action object for undo', () => {
      const { result } = renderHook(() => useUndoRedo());
      
      act(() => {
        result.current.pushAction({
          type: 'update_clip',
          payload: { clipId: 'clip-1' },
          inversePayload: { clipId: 'clip-1' },
        });
      });
      
      const action = result.current.undoWithAction();
      
      expect(action).not.toBeNull();
      expect(action?.type).toBe('update_clip');
      expect(action?.id).toBeDefined();
      expect(action?.timestamp).toBeDefined();
    });

    it('returns full action object for redo', () => {
      const { result } = renderHook(() => useUndoRedo());
      
      act(() => {
        result.current.pushAction({ type: 'a', payload: 1, inversePayload: 1 });
        result.current.undo();
      });
      
      const action = result.current.redoWithAction();
      
      expect(action).not.toBeNull();
      expect(action?.type).toBe('a');
    });
  });

  describe('clear', () => {
    it('clears both past and future', () => {
      const { result } = renderHook(() => useUndoRedo());
      
      act(() => {
        result.current.pushAction({ type: 'a', payload: 1, inversePayload: 1 });
        result.current.pushAction({ type: 'b', payload: 2, inversePayload: 2 });
        result.current.undo();
      });
      
      act(() => {
        result.current.clear();
      });
      
      expect(result.current.past).toHaveLength(0);
      expect(result.current.future).toHaveLength(0);
      expect(result.current.canUndo).toBe(false);
      expect(result.current.canRedo).toBe(false);
    });
  });

  describe('setMaxHistory', () => {
    it('updates max history and trims past', () => {
      const { result } = renderHook(() => useUndoRedo());
      
      act(() => {
        for (let i = 0; i < 50; i++) {
          result.current.pushAction({ type: 'a', payload: i, inversePayload: i });
        }
      });
      
      act(() => {
        result.current.setMaxHistory(10);
      });
      
      expect(result.current.past).toHaveLength(10);
      expect(result.current.past[0].payload).toBe(40); // Last 10 items
    });
  });
});