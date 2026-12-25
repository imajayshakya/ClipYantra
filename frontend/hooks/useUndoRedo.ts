// useUndoRedo hook - manages undo/redo history for editor actions

import { useState, useCallback } from 'react';
import type { EditorAction, UndoRedoState } from '@/types/draft';

const MAX_HISTORY = 100;

export function useUndoRedo() {
  const [state, setState] = useState<UndoRedoState>({
    past: [],
    future: [],
    maxHistory: MAX_HISTORY,
  });

  const pushAction = useCallback((
    action: Omit<EditorAction, 'id' | 'timestamp'> & { inversePayload: unknown }
  ) => {
    const newAction: EditorAction = {
      ...action,
      id: crypto.randomUUID(),
      timestamp: Date.now(),
    };

    setState(prev => {
      const newPast = [...prev.past, newAction];
      // Trim history if exceeds max
      if (newPast.length > prev.maxHistory) {
        newPast.shift();
      }
      return {
        ...prev,
        past: newPast,
        future: [], // Clear future on new action
      };
    });
  }, []);

  const undo = useCallback(() => {
    // Capture the return value BEFORE state update (synchronously from current state)
    const lastAction = state.past[state.past.length - 1];
    const inversePayload = lastAction?.inversePayload ?? null;
    
    setState(prev => {
      if (prev.past.length === 0) return prev;

      const lastAction = prev.past[prev.past.length - 1];
      const newPast = prev.past.slice(0, -1);
      const newFuture = [lastAction, ...prev.future];

      return {
        ...prev,
        past: newPast,
        future: newFuture,
      };
    });

    // Return the action to undo so caller can apply inverse
    return inversePayload;
  }, [state.past]);

  const redo = useCallback(() => {
    // Capture the return value BEFORE state update
    const nextAction = state.future[0];
    const payload = nextAction?.payload ?? null;
    
    setState(prev => {
      if (prev.future.length === 0) return prev;

      const nextAction = prev.future[0];
      const newFuture = prev.future.slice(1);
      const newPast = [...prev.past, nextAction];

      return {
        ...prev,
        past: newPast,
        future: newFuture,
      };
    });

    // Return the action to redo so caller can apply
    return payload;
  }, [state.future]);

  const canUndo = state.past.length > 0;
  const canRedo = state.future.length > 0;

  const clear = useCallback(() => {
    setState(prev => ({
      ...prev,
      past: [],
      future: [],
    }));
  }, []);

  const setMaxHistory = useCallback((max: number) => {
    setState(prev => ({
      ...prev,
      maxHistory: max,
      past: prev.past.slice(-max),
    }));
  }, []);

  // For programmatic undo/redo with action data
  const undoWithAction = useCallback((): EditorAction | null => {
    // Capture the return value BEFORE state update
    const actionToReturn = state.past[state.past.length - 1] ?? null;
    
    if (!actionToReturn) return null;
    
    setState(prev => {
      if (prev.past.length === 0) return prev;
      
      return {
        ...prev,
        past: prev.past.slice(0, -1),
        future: [actionToReturn, ...prev.future],
      };
    });
    
    return actionToReturn;
  }, [state.past]);

  const redoWithAction = useCallback((): EditorAction | null => {
    // Capture the return value BEFORE state update
    const actionToReturn = state.future[0] ?? null;
    
    if (!actionToReturn) return null;
    
    setState(prev => {
      if (prev.future.length === 0) return prev;
      
      return {
        ...prev,
        past: [...prev.past, actionToReturn],
        future: prev.future.slice(1),
      };
    });
    
    return actionToReturn;
  }, [state.future]);

  return {
    // State
    past: state.past,
    future: state.future,
    canUndo,
    canRedo,
    
    // Actions
    pushAction,
    undo,
    redo,
    undoWithAction,
    redoWithAction,
    clear,
    setMaxHistory,
  };
}

export type UseUndoRedoReturn = ReturnType<typeof useUndoRedo>;