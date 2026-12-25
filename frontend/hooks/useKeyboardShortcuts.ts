// useKeyboardShortcuts - Global keyboard shortcuts with focus management

'use client';

import { useEffect, useCallback, useRef } from 'react';

interface KeyboardShortcut {
  key: string;
  ctrlKey?: boolean;
  shiftKey?: boolean;
  altKey?: boolean;
  metaKey?: boolean;
  action: () => void;
  description: string;
  preventDefault?: boolean;
  stopPropagation?: boolean;
  allowInInputs?: boolean; // If true, shortcut works even in input fields
}

interface UseKeyboardShortcutsOptions {
  shortcuts: KeyboardShortcut[];
  enabled?: boolean;
  target?: HTMLElement | Document; // Default: document
}

export function useKeyboardShortcuts({
  shortcuts,
  enabled = true,
  target = typeof document !== 'undefined' ? document : null,
}: UseKeyboardShortcutsOptions) {
  const shortcutsRef = useRef(shortcuts);
  shortcutsRef.current = shortcuts;

  const isInputFocused = useCallback(() => {
    const activeElement = document.activeElement;
    if (!activeElement) return false;
    
    const tagName = activeElement.tagName.toLowerCase();
    if (tagName === 'input' || tagName === 'textarea' || tagName === 'select') {
      return true;
    }
    if (activeElement.isContentEditable) {
      return true;
    }
    return false;
  }, []);

  const handleKeyDown = useCallback((event: KeyboardEvent) => {
    if (!enabled) return;

    // Check if we should ignore shortcuts in input fields
    const inputFocused = isInputFocused();
    
    for (const shortcut of shortcutsRef.current) {
      // Skip if not allowed in inputs and input is focused
      if (!shortcut.allowInInputs && inputFocused) {
        continue;
      }

      const keyMatches = event.key.toLowerCase() === shortcut.key.toLowerCase();
      const ctrlMatches = !!shortcut.ctrlKey === (event.ctrlKey || event.metaKey); // Treat meta as ctrl for cross-platform
      const shiftMatches = !!shortcut.shiftKey === event.shiftKey;
      const altMatches = !!shortcut.altKey === event.altKey;
      const metaMatches = !!shortcut.metaKey === event.metaKey;

      if (keyMatches && ctrlMatches && shiftMatches && altMatches && metaMatches) {
        if (shortcut.preventDefault !== false) {
          event.preventDefault();
        }
        if (shortcut.stopPropagation) {
          event.stopPropagation();
        }
        shortcut.action();
        break; // Only trigger first matching shortcut
      }
    }
  }, [enabled, isInputFocused]);

  useEffect(() => {
    if (!target) return;
    
    target.addEventListener('keydown', handleKeyDown);
    return () => {
      target.removeEventListener('keydown', handleKeyDown);
    };
  }, [target, handleKeyDown, enabled]);

  // Return helper to check if a shortcut is registered
  const isShortcutRegistered = useCallback((key: string, modifiers?: Partial<KeyboardShortcut>) => {
    return shortcutsRef.current.some(s => {
      if (s.key.toLowerCase() !== key.toLowerCase()) return false;
      if (modifiers?.ctrlKey !== undefined && !!s.ctrlKey !== !!modifiers.ctrlKey) return false;
      if (modifiers?.shiftKey !== undefined && !!s.shiftKey !== !!modifiers.shiftKey) return false;
      if (modifiers?.altKey !== undefined && !!s.altKey !== !!modifiers.altKey) return false;
      if (modifiers?.metaKey !== undefined && !!s.metaKey !== !!modifiers.metaKey) return false;
      return true;
    });
  }, []);

  return { isShortcutRegistered };
}

// Pre-defined shortcut groups for Clip Studio
export const PREVIEW_SHORTCUTS: Omit<KeyboardShortcut, 'action'>[] = [
  { key: ' ', description: 'Play/Pause', preventDefault: true },
  { key: 'k', description: 'Play/Pause (alternative)', preventDefault: true },
  { key: 'ArrowLeft', description: 'Seek backward 5s', preventDefault: true },
  { key: 'ArrowRight', description: 'Seek forward 5s', preventDefault: true },
  { key: 'ArrowUp', description: 'Volume up', preventDefault: true },
  { key: 'ArrowDown', description: 'Volume down', preventDefault: true },
  { key: 'm', description: 'Toggle mute', preventDefault: true },
  { key: 'f', description: 'Toggle fullscreen', preventDefault: true },
  { key: 'a', description: 'Toggle aspect ratio (16:9 / 9:16)', preventDefault: true },
  { key: '0', description: 'Seek to start', preventDefault: true },
  { key: 'Home', description: 'Seek to start', preventDefault: true },
  { key: 'End', description: 'Seek to end', preventDefault: true },
];

export const TIMELINE_SHORTCUTS: Omit<KeyboardShortcut, 'action'>[] = [
  { key: 'ArrowLeft', description: 'Nudge playhead left', preventDefault: true },
  { key: 'ArrowRight', description: 'Nudge playhead right', preventDefault: true },
  { key: 'ArrowLeft', shiftKey: true, description: 'Nudge playhead left (large)', preventDefault: true },
  { key: 'ArrowRight', shiftKey: true, description: 'Nudge playhead right (large)', preventDefault: true },
  { key: '=', description: 'Zoom in', preventDefault: true },
  { key: '-', description: 'Zoom out', preventDefault: true },
  { key: '0', description: 'Zoom to fit', preventDefault: true },
  { key: 't', description: 'Trim selected clip to numeric boundaries', preventDefault: true },
  { key: 's', description: 'Split clip at playhead', preventDefault: true },
  { key: 'm', description: 'Merge adjacent selected clip', preventDefault: true },
  { key: 'Delete', description: 'Delete selected clip', preventDefault: true },
  { key: 'Backspace', description: 'Delete selected clip', preventDefault: true },
  { key: 'z', ctrlKey: true, description: 'Undo', preventDefault: true },
  { key: 'y', ctrlKey: true, description: 'Redo', preventDefault: true },
  { key: 'z', ctrlKey: true, shiftKey: true, description: 'Redo (alternative)', preventDefault: true },
];

export const EDITOR_SHORTCUTS: Omit<KeyboardShortcut, 'action'>[] = [
  { key: 'e', description: 'Toggle export dialog', preventDefault: true },
  { key: 's', ctrlKey: true, description: 'Save draft', preventDefault: true },
  { key: '/', description: 'Focus search / command palette', preventDefault: true },
  { key: 'Escape', description: 'Close dialogs / exit fullscreen / clear selection', preventDefault: true },
];

// Helper to create shortcut handlers with common patterns
export function createShortcutHandler(
  action: () => void,
  options: Partial<Omit<KeyboardShortcut, 'key' | 'action'>> = {}
): KeyboardShortcut {
  return {
    key: '',
    action,
    description: '',
    preventDefault: true,
    stopPropagation: false,
    allowInInputs: false,
    ...options,
  };
}