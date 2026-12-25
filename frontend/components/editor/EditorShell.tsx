// EditorShell - Main 4-pane layout for Clip Studio editor

'use client';

import React, { useState, useEffect, useCallback } from 'react';
import { DraftProvider, useDraftContext } from './DraftProvider';
import { TopBar } from './TopBar';
import { LeftContextPanel } from './LeftContextPanel';
import { RightInspectorPanel } from './RightInspectorPanel';
import { BottomTimeline } from './BottomTimeline';
import { PreviewCanvas } from './PreviewCanvas';

interface EditorShellProps {
  draftId: string;
}

function EditorShellInner({ draftId }: EditorShellProps) {
  const { fetchDraft, isLoading, error, editorState } = useDraftContext();
  const [layout, setLayout] = useState<'full' | 'compact'>('full');
  const [leftPanelWidth, setLeftPanelWidth] = useState(320);
  const [rightPanelWidth, setRightPanelWidth] = useState(320);
  const [timelineHeight, setTimelineHeight] = useState(280);

  // Fetch draft on mount
  useEffect(() => {
    fetchDraft(draftId);
  }, [draftId, fetchDraft]);

  // Resize logic - mouse drag
  const startResize = useCallback((e: React.MouseEvent, side: 'left' | 'right' | 'bottom') => {
    e.preventDefault();
    e.stopPropagation();
    
    const startX = e.clientX;
    const startY = e.clientY;
    
    let startSize = 0;
    const shell = document.querySelector('.editor-shell');
    if (!shell) return;

    if (side === 'left') {
      startSize = leftPanelWidth;
    } else if (side === 'right') {
      startSize = rightPanelWidth;
    } else {
      startSize = timelineHeight;
    }

    const onMouseMove = (moveEvent: MouseEvent) => {
      const deltaX = moveEvent.clientX - startX;
      const deltaY = moveEvent.clientY - startY;
      
      if (side === 'left') {
        setLeftPanelWidth(Math.max(240, Math.min(600, startSize + deltaX)));
      } else if (side === 'right') {
        setRightPanelWidth(Math.max(240, Math.min(600, startSize - deltaX)));
      } else {
        setTimelineHeight(Math.max(160, Math.min(600, startSize + deltaY)));
      }
    };

    const onMouseUp = () => {
      document.removeEventListener('mousemove', onMouseMove);
      document.removeEventListener('mouseup', onMouseUp);
    };

    document.addEventListener('mousemove', onMouseMove);
    document.addEventListener('mouseup', onMouseUp);
  }, [leftPanelWidth, rightPanelWidth, timelineHeight]);

  // Resize logic - keyboard
  const handleKeyResize = useCallback((e: React.KeyboardEvent, side: 'left' | 'right' | 'bottom') => {
    const step = e.shiftKey ? 40 : 10;
    let delta = 0;
    
    switch (e.key) {
      case 'ArrowLeft':
        delta = side === 'right' ? step : -step;
        break;
      case 'ArrowRight':
        delta = side === 'right' ? -step : step;
        break;
      case 'ArrowUp':
        delta = side === 'bottom' ? -step : 0;
        break;
      case 'ArrowDown':
        delta = side === 'bottom' ? step : 0;
        break;
      default:
        return;
    }
    
    e.preventDefault();
    
    if (side === 'left') {
      setLeftPanelWidth(prev => Math.max(240, Math.min(600, prev + delta)));
    } else if (side === 'right') {
      setRightPanelWidth(prev => Math.max(240, Math.min(600, prev - delta)));
    } else {
      setTimelineHeight(prev => Math.max(160, Math.min(600, prev + delta)));
    }
  }, []);

  if (isLoading) {
    return (
      <div className="editor-shell loading" role="status" aria-label="Loading editor">
        <div className="loading-spinner" />
        <span>Loading editor...</span>
      </div>
    );
  }

  if (error) {
    return (
      <div className="editor-shell error" role="alert">
        <h2>Failed to load editor</h2>
        <p>{error.message}</p>
        <button onClick={() => fetchDraft(draftId)} className="retry-button">
          Retry
        </button>
      </div>
    );
  }

  return (
    <div className="editor-shell" data-layout={layout}>
      <TopBar onLayoutChange={setLayout} />
      
      <div className="editor-main">
        {/* Left Context Panel - Resizable */}
        <div 
          className="editor-pane left-context"
          style={{ width: leftPanelWidth }}
          role="complementary"
          aria-label="Context panel"
        >
          <LeftContextPanel />
          <div 
            className="resize-handle vertical"
            onMouseDown={(e) => startResize(e, 'left')}
            role="separator"
            aria-label="Resize left panel"
            aria-valuenow={leftPanelWidth}
            aria-valuemin={240}
            aria-valuemax={600}
            tabIndex={0}
            onKeyDown={(e) => handleKeyResize(e, 'left')}
          />
        </div>

        {/* Center Preview Area */}
        <div className="editor-pane center-preview" role="main" aria-label="Video preview">
          <PreviewCanvas />
        </div>

        {/* Right Inspector Panel - Resizable */}
        <div 
          className="editor-pane right-inspector"
          style={{ width: rightPanelWidth }}
          role="complementary"
          aria-label="Inspector panel"
        >
          <div 
            className="resize-handle vertical"
            onMouseDown={(e) => startResize(e, 'right')}
            role="separator"
            aria-label="Resize right panel"
                      aria-valuenow={rightPanelWidth}
                      aria-valuemin={240}
                      aria-valuemax={600}
            tabIndex={0}
            onKeyDown={(e) => handleKeyResize(e, 'right')}
          />
          <RightInspectorPanel />
        </div>
      </div>

      {/* Bottom Timeline - Resizable */}
      <div 
        className="editor-pane bottom-timeline"
        style={{ height: timelineHeight }}
        role="complementary"
        aria-label="Timeline panel"
      >
        <div 
          className="resize-handle horizontal"
          onMouseDown={(e) => startResize(e, 'bottom')}
          role="separator"
          aria-label="Resize timeline"
          aria-valuenow={timelineHeight}
          aria-valuemin={160}
          aria-valuemax={600}
          tabIndex={0}
          onKeyDown={(e) => handleKeyResize(e, 'bottom')}
        />
        <BottomTimeline />
      </div>

      {/* Global resize handlers */}
      <div 
        className="resize-overlay"
        style={{ display: layout === 'compact' ? 'none' : 'block' }}
      />
    </div>
  );
}

export function EditorShell({ draftId }: EditorShellProps) {
  return (
    <DraftProvider>
      <EditorShellInner draftId={draftId} />
    </DraftProvider>
  );
}