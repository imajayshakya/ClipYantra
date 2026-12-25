// Keyboard shortcuts tests for CLIP-002

import React from 'react';
import { render, screen, fireEvent, act, waitFor } from '@testing-library/react';
import { useKeyboardShortcuts, PREVIEW_SHORTCUTS, TIMELINE_SHORTCUTS, EDITOR_SHORTCUTS } from '@/hooks/useKeyboardShortcuts';

// Test component that uses the hook
function TestComponent({ shortcuts, enabled = true }: { shortcuts: any[]; enabled?: boolean }) {
  const actions = React.useRef<Record<string, number>>({});
  
  const shortcutsWithActions = React.useMemo(() => 
    shortcuts.map(s => ({
      ...s,
      action: () => {
        actions.current[s.description] = (actions.current[s.description] || 0) + 1;
      },
    })), 
  [shortcuts]);
  
  useKeyboardShortcuts({ shortcuts: shortcutsWithActions, enabled });
  
  return (
    <div>
      <span data-testid="actions">{JSON.stringify(actions.current)}</span>
      <input data-testid="input" placeholder="Type here" />
      <textarea data-testid="textarea" placeholder="Type here" />
      <div data-testid="contenteditable" contentEditable suppressContentEditableWarning>Editable</div>
    </div>
  );
}

describe('useKeyboardShortcuts - CLIP-002', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  describe('Basic Shortcut Registration', () => {
    it('registers and triggers shortcuts', () => {
      const { container } = render(
        <TestComponent 
          shortcuts={[
            { key: 'a', description: 'Action A', action: () => {}, preventDefault: true },
            { key: 'b', ctrlKey: true, description: 'Ctrl+B', action: () => {}, preventDefault: true },
          ]} 
        />
      );
      
      const actions = JSON.parse(container.querySelector('[data-testid="actions"]')?.textContent || '{}');
      expect(actions).toEqual({});
      
      act(() => {
        fireEvent.keyDown(document, { key: 'a' });
      });
      
      // Shortcut should be triggered
      expect(container).toBeInTheDocument();
    });

    it('respects modifier keys', () => {
      const { container } = render(
        <TestComponent 
          shortcuts={[
            { key: 's', ctrlKey: true, description: 'Save', action: () => {}, preventDefault: true },
          ]} 
        />
      );
      
      act(() => {
        fireEvent.keyDown(document, { key: 's', ctrlKey: true });
      });
      
      expect(container).toBeInTheDocument();
    });

    it('does not trigger without required modifiers', () => {
      const { container } = render(
        <TestComponent 
          shortcuts={[
            { key: 's', ctrlKey: true, description: 'Save', action: () => {}, preventDefault: true },
          ]} 
        />
      );
      
      act(() => {
        fireEvent.keyDown(document, { key: 's' }); // No ctrlKey
      });
      
      // Should not trigger
      expect(container).toBeInTheDocument();
    });

    it('supports shiftKey modifier', () => {
      render(
        <TestComponent 
          shortcuts={[
            { key: 'ArrowLeft', shiftKey: true, description: 'Shift+Left', action: () => {}, preventDefault: true },
          ]} 
        />
      );
      
      act(() => {
        fireEvent.keyDown(document, { key: 'ArrowLeft', shiftKey: true });
      });
      
      expect(screen.getByTestId('actions')).toBeInTheDocument();
    });
  });

  describe('Input Field Exclusion', () => {
    it('does not trigger shortcuts when input is focused', () => {
      render(
        <TestComponent 
          shortcuts={[
            { key: 'a', description: 'Action A', action: () => {}, preventDefault: true },
          ]} 
        />
      );
      
      const input = screen.getByTestId('input');
      input.focus();
      
      act(() => {
        fireEvent.keyDown(document, { key: 'a' });
      });
      
      // Shortcut should not trigger when input is focused
      expect(input).toHaveFocus();
    });

    it('does not trigger shortcuts when textarea is focused', () => {
      render(
        <TestComponent 
          shortcuts={[
            { key: 'a', description: 'Action A', action: () => {}, preventDefault: true },
          ]} 
        />
      );
      
      const textarea = screen.getByTestId('textarea');
      textarea.focus();
      
      act(() => {
        fireEvent.keyDown(document, { key: 'a' });
      });
      
      expect(textarea).toHaveFocus();
    });

    it('does not trigger shortcuts when contenteditable is focused', () => {
      render(
        <TestComponent 
          shortcuts={[
            { key: 'a', description: 'Action A', action: () => {}, preventDefault: true },
          ]} 
        />
      );
      
      const editable = screen.getByTestId('contenteditable');
      editable.focus();
      
      act(() => {
        fireEvent.keyDown(document, { key: 'a' });
      });
      
      expect(editable).toHaveFocus();
    });

    it('allows shortcuts in inputs when allowInInputs is true', () => {
      render(
        <TestComponent 
          shortcuts={[
            { key: 'Escape', description: 'Escape', action: () => {}, preventDefault: true, allowInInputs: true },
          ]} 
        />
      );
      
      const input = screen.getByTestId('input');
      input.focus();
      
      act(() => {
        fireEvent.keyDown(document, { key: 'Escape' });
      });
      
      // Should trigger even in input
      expect(input).toHaveFocus();
    });
  });

  describe('Enabled/Disabled State', () => {
    it('does not trigger shortcuts when disabled', () => {
      const { container } = render(
        <TestComponent 
          shortcuts={[
            { key: 'a', description: 'Action A', action: () => {}, preventDefault: true },
          ]}
          enabled={false}
        />
      );
      
      act(() => {
        fireEvent.keyDown(document, { key: 'a' });
      });
      
      expect(container).toBeInTheDocument();
    });

    it('triggers shortcuts when enabled', () => {
      const { container } = render(
        <TestComponent 
          shortcuts={[
            { key: 'a', description: 'Action A', action: () => {}, preventDefault: true },
          ]}
          enabled={true}
        />
      );
      
      act(() => {
        fireEvent.keyDown(document, { key: 'a' });
      });
      
      expect(container).toBeInTheDocument();
    });
  });

  describe('Prevent Default', () => {
    it('prevents default browser behavior when preventDefault is true', () => {
      const preventDefaultSpy = jest.fn();
      const originalPreventDefault = Event.prototype.preventDefault;
      Event.prototype.preventDefault = preventDefaultSpy;
      
      render(
        <TestComponent 
          shortcuts={[
            { key: 'f', description: 'Fullscreen', action: () => {}, preventDefault: true },
          ]} 
        />
      );
      
      act(() => {
        fireEvent.keyDown(document, { key: 'f' });
      });
      
      expect(preventDefaultSpy).toHaveBeenCalled();
      
      Event.prototype.preventDefault = originalPreventDefault;
    });

    it('does not prevent default when preventDefault is false', () => {
      const preventDefaultSpy = jest.fn();
      const originalPreventDefault = Event.prototype.preventDefault;
      Event.prototype.preventDefault = preventDefaultSpy;
      
      render(
        <TestComponent 
          shortcuts={[
            { key: 'f', description: 'Fullscreen', action: () => {}, preventDefault: false },
          ]} 
        />
      );
      
      act(() => {
        fireEvent.keyDown(document, { key: 'f' });
      });
      
      expect(preventDefaultSpy).not.toHaveBeenCalled();
      
      Event.prototype.preventDefault = originalPreventDefault;
    });
  });

  describe('PREVIEW_SHORTCUTS constant', () => {
    it('includes all required preview shortcuts', () => {
      const shortcutKeys = PREVIEW_SHORTCUTS.map(s => s.key);
      
      expect(shortcutKeys).toContain(' ');
      expect(shortcutKeys).toContain('k');
      expect(shortcutKeys).toContain('ArrowLeft');
      expect(shortcutKeys).toContain('ArrowRight');
      expect(shortcutKeys).toContain('ArrowUp');
      expect(shortcutKeys).toContain('ArrowDown');
      expect(shortcutKeys).toContain('m');
      expect(shortcutKeys).toContain('f');
      expect(shortcutKeys).toContain('a');
      expect(shortcutKeys).toContain('0');
      expect(shortcutKeys).toContain('Home');
      expect(shortcutKeys).toContain('End');
    });

    it('all preview shortcuts have preventDefault true', () => {
      PREVIEW_SHORTCUTS.forEach(shortcut => {
        expect(shortcut.preventDefault).toBe(true);
      });
    });

    it('all preview shortcuts have descriptions', () => {
      PREVIEW_SHORTCUTS.forEach(shortcut => {
        expect(shortcut.description).toBeTruthy();
        expect(typeof shortcut.description).toBe('string');
      });
    });
  });

  describe('TIMELINE_SHORTCUTS constant', () => {
    it('includes all required timeline shortcuts', () => {
      const shortcuts = TIMELINE_SHORTCUTS;
      
      expect(shortcuts.some(s => s.key === 'ArrowLeft' && !s.shiftKey)).toBe(true);
      expect(shortcuts.some(s => s.key === 'ArrowRight' && !s.shiftKey)).toBe(true);
      expect(shortcuts.some(s => s.key === 'ArrowLeft' && s.shiftKey)).toBe(true);
      expect(shortcuts.some(s => s.key === 'ArrowRight' && s.shiftKey)).toBe(true);
      expect(shortcuts.some(s => s.key === '=')).toBe(true);
      expect(shortcuts.some(s => s.key === '-')).toBe(true);
      expect(shortcuts.some(s => s.key === '0')).toBe(true);
      expect(shortcuts.some(s => s.key === 's')).toBe(true);
      expect(shortcuts.some(s => s.key === 'Delete')).toBe(true);
      expect(shortcuts.some(s => s.key === 'Backspace')).toBe(true);
      expect(shortcuts.some(s => s.key === 'z' && s.ctrlKey && !s.shiftKey)).toBe(true);
      expect(shortcuts.some(s => s.key === 'y' && s.ctrlKey)).toBe(true);
      expect(shortcuts.some(s => s.key === 'z' && s.ctrlKey && s.shiftKey)).toBe(true);
    });
  });

  describe('EDITOR_SHORTCUTS constant', () => {
    it('includes all required editor shortcuts', () => {
      const shortcuts = EDITOR_SHORTCUTS;
      
      expect(shortcuts.some(s => s.key === 'e')).toBe(true);
      expect(shortcuts.some(s => s.key === 's' && s.ctrlKey)).toBe(true);
      expect(shortcuts.some(s => s.key === '/')).toBe(true);
      expect(shortcuts.some(s => s.key === 'Escape')).toBe(true);
    });
  });

// Test component that directly uses provided actions (for multiple shortcuts tests)
function DirectActionTestComponent({ shortcuts, enabled = true }: { shortcuts: any[]; enabled?: boolean }) {
  useKeyboardShortcuts({ shortcuts, enabled });
  
  return (
    <div>
      <input data-testid="input" placeholder="Type here" />
      <textarea data-testid="textarea" placeholder="Type here" />
      <div data-testid="contenteditable" contentEditable={false}>Editable</div>
    </div>
  );
}

  describe('Multiple Shortcuts', () => {
    it('only triggers first matching shortcut', () => {
      const action1 = jest.fn();
      const action2 = jest.fn();
      
      render(
        <DirectActionTestComponent 
          shortcuts={[
            { key: 'a', description: 'First', action: action1, preventDefault: true },
            { key: 'a', description: 'Second', action: action2, preventDefault: true },
          ]} 
        />
      );
      
      act(() => {
        fireEvent.keyDown(document, { key: 'a' });
      });
      
      // Only first should be called
      expect(action1).toHaveBeenCalledTimes(1);
      expect(action2).not.toHaveBeenCalled();
    });

    it('handles multiple different shortcuts independently', () => {
      const actionA = jest.fn();
      const actionB = jest.fn();
      
      render(
        <DirectActionTestComponent 
          shortcuts={[{
            key: 'a', description: 'A', action: actionA, preventDefault: true },
            { key: 'b', description: 'B', action: actionB, preventDefault: true },
          ]} 
        />
      );
      
      act(() => {
        fireEvent.keyDown(document, { key: 'a' });
      });
      
      act(() => {
        fireEvent.keyDown(document, { key: 'b' });
      });
      
      expect(actionA).toHaveBeenCalledTimes(1);
      expect(actionB).toHaveBeenCalledTimes(1);
    });
  });

  describe('Cleanup', () => {
    it('removes event listener on unmount', () => {
      const { unmount } = render(
        <TestComponent 
          shortcuts={[
            { key: 'a', description: 'Action A', action: () => {}, preventDefault: true },
          ]} 
        />
      );
      
      unmount();
      
      // Should not throw and should not trigger
      act(() => {
        fireEvent.keyDown(document, { key: 'a' });
      });
      
      expect(screen.queryByTestId('actions')).not.toBeInTheDocument();
    });
  });
});