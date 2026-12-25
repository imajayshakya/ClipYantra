// TimelineClip - Clip block with drag handle, trim handles, label, color by type

'use client';

import React, { useState, useRef, useCallback, useEffect } from 'react';
import { useDraggable, useDroppable, useDndMonitor } from '@dnd-kit/core';
import type { DragStartEvent } from '@dnd-kit/core';
import { CSS } from '@dnd-kit/utilities';
import { 
  GripVerticalIcon, 
  MaximizeIcon, 
  MinimizeIcon,
  CopyIcon,
  ScissorsIcon,
  Trash2Icon
} from 'lucide-react';
import type { TimelineTrack as TimelineTrackType, TimelineClip as TimelineClipType } from '@/types/draft';

const TRACK_COLORS = {
  video: '#3B82F6',
  audio: '#EF4444',
  captions: '#10B981',
  broll: '#F59E0B',
  effects: '#8B5CF6',
};

interface TimelineClipComponentProps {
  clip: TimelineClipType;
  track: TimelineTrackType;
  zoomLevel: number;
  pixelsPerSecond: number;
  isPlaying: boolean;
  playheadPosition: number;
  isSelected: boolean;
  isActive: boolean;
  onDragStart: (clipId: string) => void;
  onDragEnd: (clipId: string, newTrackId: string, newStartTime: number) => void;
  onResize: (clipId: string, newStartTime: number, newEndTime: number) => void;
  onClick: (e: React.SyntheticEvent, multiSelect?: boolean) => void;
  onContextMenu?: (e: React.MouseEvent, clip: TimelineClipType) => void;
}

const MIN_CLIP_WIDTH = 20; // pixels
const MIN_CLIP_DURATION = 0.1; // seconds (100ms)
const SNAP_THRESHOLD = 0.5; // seconds

export function TimelineClipComponent({ 
  clip, 
  track, 
  zoomLevel, 
  pixelsPerSecond, 
  isPlaying, 
  playheadPosition,
  isSelected, 
  isActive,
  onDragStart,
  onDragEnd,
  onResize,
  onClick,
  onContextMenu,
}: TimelineClipComponentProps) {
  const [isResizing, setIsResizing] = useState<'start' | 'end' | null>(null);
  const [showContextMenu, setShowContextMenu] = useState(false);
  const [contextMenuPosition, setContextMenuPosition] = useState({ x: 0, y: 0 });
  
  const clipRef = useRef<HTMLDivElement>(null);
  const leftHandleRef = useRef<HTMLDivElement>(null);
  const rightHandleRef = useRef<HTMLDivElement>(null);
  const resizingRef = useRef<'start' | 'end' | null>(null);
  const resizeStartXRef = useRef(0);
  const resizeStartTimeRef = useRef(0);
  
  const clipWidth = Math.max((clip.end_time - clip.start_time) * pixelsPerSecond, MIN_CLIP_WIDTH);
  const clipLeft = clip.start_time * pixelsPerSecond;
  const trackColor = TRACK_COLORS[track.type];

  // Clip drag for repositioning
  const clipDrag = useDraggable({
    id: `clip-drag-${clip.id}`,
    data: { clipId: clip.id, trackId: clip.track_id, clipType: track.type },
    disabled: false,
  });

  const isDragging = clipDrag.isDragging;
  const transform = clipDrag.transform;

  // Drop zone for clip to move between tracks
  const clipDrop = useDroppable({
    id: `clip-drop-${clip.id}`,
    data: { clipId: clip.id, trackId: clip.track_id },
    disabled: false,
  });

  const isDropOver = clipDrop.isOver;

  // Monitor dnd-kit drag events to call onDragStart callback
  useDndMonitor({
    onDragStart: (event: DragStartEvent) => {
      const activeId = event.active.id;
      if (activeId === `clip-drag-${clip.id}`) {
        onDragStart(clip.id);
      }
    },
  });

  const handleMouseDown = (e: React.MouseEvent) => {
    if (e.button !== 0) return;
    
      // Handle trim handle clicks - start resize
    if (e.target === leftHandleRef.current || (e.target as HTMLElement).closest('.clip-handle.left')) {
      e.preventDefault();
      e.stopPropagation();
      startResize('start', e);
        return;
      }
      if (e.target === rightHandleRef.current || (e.target as HTMLElement).closest('.clip-handle.right')) {
      e.preventDefault();
      e.stopPropagation();
      startResize('end', e);
        return;
    }
    
      // For other clicks, let the click event propagate to onClick handler
      // Don't stop propagation here - let handleClick handle it
  };

  const startResize = (edge: 'start' | 'end', e: React.MouseEvent) => {
    resizingRef.current = edge;
    resizeStartXRef.current = e.clientX;
    resizeStartTimeRef.current = edge === 'start' ? clip.start_time : clip.end_time;
    setIsResizing(edge);
    document.addEventListener('mousemove', handleResizeMove);
    document.addEventListener('mouseup', handleResizeEnd);
  };

  const handleResizeMove = (e: MouseEvent) => {
    const edge = resizingRef.current;
    if (!edge) return;
    
    const deltaX = e.clientX - resizeStartXRef.current;
    const deltaTime = deltaX / pixelsPerSecond;
    
    let newStartTime = clip.start_time;
    let newEndTime = clip.end_time;
    
    if (edge === 'start') {
      newStartTime = Math.max(0, Math.min(clip.end_time - MIN_CLIP_DURATION, resizeStartTimeRef.current + deltaTime));
    } else {
      newEndTime = Math.max(clip.start_time + MIN_CLIP_DURATION, resizeStartTimeRef.current + deltaTime);
    }
    
    // Snap to nearby clip boundaries
    // This would need access to other clips on the track
    
    onResize(clip.id, newStartTime, newEndTime);
  };

  const handleResizeEnd = () => {
    if (!resizingRef.current) return;
    document.removeEventListener('mousemove', handleResizeMove);
    document.removeEventListener('mouseup', handleResizeEnd);
    resizingRef.current = null;
    setIsResizing(null);
  };

  // Handle keyboard nudge for selected clip
  const handleKeyDown = (e: React.KeyboardEvent) => {
    const step = 1 / 30; // 1 frame at 30fps
    const largeStep = 1; // 1 second
    
    switch (e.key) {
      case 'ArrowLeft':
        e.preventDefault();
        if (e.shiftKey) {
          onResize(clip.id, Math.max(0, clip.start_time - (e.altKey ? largeStep : step)), clip.end_time);
        } else {
          // Nudge clip start
          onDragEnd(clip.id, clip.track_id, Math.max(0, clip.start_time - (e.altKey ? largeStep : step)));
        }
        break;
      case 'ArrowRight':
        e.preventDefault();
        if (e.shiftKey) {
          onResize(clip.id, clip.start_time, clip.end_time + (e.altKey ? largeStep : step));
        } else {
          // Nudge clip start
          onDragEnd(clip.id, clip.track_id, clip.start_time + (e.altKey ? largeStep : step));
        }
        break;
      case 'Enter':
      case ' ':
        e.preventDefault();
        onClick(e, false);
        break;
      case 'Delete':
      case 'Backspace':
        e.preventDefault();
        console.log('Delete clip:', clip.id);
        break;
      case 'Escape':
        setShowContextMenu(false);
        break;
    }
  };

  const handleContextMenu = (e: React.MouseEvent) => {
    e.preventDefault();
    if (onContextMenu) {
      onContextMenu(e, clip);
    } else {
      setContextMenuPosition({ x: e.clientX, y: e.clientY });
      setShowContextMenu(true);
    }
  };

  // Double click for editing
  const handleDoubleClick = (e: React.MouseEvent) => {
    e.stopPropagation();
    console.log('Edit clip:', clip.id);
    // Open inspector or edit mode
  };

  // Render clip content based on type
  const renderClipContent = () => {
    const contentWidth = clipWidth;
    
    if (track.type === 'audio' && clip.waveformData) {
      return (
        <div className="clip-waveform" style={{ width: contentWidth }} data-testid="clip-waveform">
          {clip.waveformData.map((value, i) => (
            <div 
              key={i} 
              className="waveform-bar"
              style={{ 
                height: `${value * 100}%`,
                left: `${(i / clip.waveformData.length) * 100}%`,
              }} 
            />
          ))}
        </div>
      );
    }
    
    if (track.type === 'captions' && clip.captionText) {
      return (
        <div className="clip-caption-text" style={{ width: contentWidth }} data-testid="clip-caption-text">
          {clip.captionText}
        </div>
      );
    }
    
    if (clip.thumbnailUrl) {
      return (
        <img 
          src={clip.thumbnailUrl} 
          alt="" 
          className="clip-thumbnail"
          style={{ width: contentWidth, height: '100%' }}
        />
      );
    }
    
    return (
      <div className="clip-placeholder" style={{ width: contentWidth, backgroundColor: trackColor }} data-testid="clip-placeholder">
        {clip.name}
      </div>
    );
  };

  // Transform for dnd-kit
  const transformStyle = transform ? CSS.Transform.toString(transform) : undefined;

  const { attributes: dragAttributes, listeners: dragListeners, setNodeRef: setDragNodeRef } = clipDrag;
  const { setNodeRef: setDropNodeRef } = clipDrop;

  const combinedRef = useCallback((node: HTMLDivElement | null) => {
    if (node) {
      clipRef.current = node;
      setDragNodeRef(node);
      setDropNodeRef(node);
    }
  }, [setDragNodeRef, setDropNodeRef]);

  // Handle clip selection without propagating track seeks or trim interactions.
  const handleClick = useCallback((e: React.SyntheticEvent) => {
    const target = e.target as HTMLElement;
    if (target.closest('.clip-handle') || target.closest('.clip-context-menu')) return;
    e.stopPropagation();
    const nativeEvent = e.nativeEvent as MouseEvent;
    onClick(e, nativeEvent.shiftKey || nativeEvent.metaKey || nativeEvent.ctrlKey);
  }, [onClick]);

  return (
    <div
        data-testid={`clip-${clip.id}`}
    >
        <div
          ref={combinedRef}
          {...dragAttributes}
          {...dragListeners}
          className={`timeline-clip ${track.type} ${isSelected ? 'selected' : ''} ${isActive ? 'active' : ''} ${isDragging ? 'dragging' : ''} ${isDropOver ? 'drop-over' : ''} ${isResizing ? `resizing-${isResizing}` : ''}`}
          style={{ 
            left: clipLeft, 
            width: clipWidth,
            borderColor: trackColor,
            transform: transformStyle,
          }}
          draggable={!track.is_locked}
                  onMouseDown={handleMouseDown}
          onClick={handleClick}
          onPointerUp={handleClick}
          onDoubleClick={handleDoubleClick}
          onContextMenu={handleContextMenu}
          onKeyDown={handleKeyDown}
          role="button"
          tabIndex={0}
          aria-label={`Clip: ${clip.name}, ${formatTime(clip.start_time)} to ${formatTime(clip.end_time)}, ${track.type} track`}
          aria-selected={isSelected}
          data-clip-id={clip.id}
          data-track-id={track.id}
          data-testid="timeline-clip"
          data-clip-testid={`clip-${clip.id}`}
        >
          <div className="clip-content" data-testid="clip-content" onClick={handleClick}>
            {renderClipContent()}
          </div>
      
      {/* Trim handles - only show when selected or hovered */}
      <div className="clip-handles">
        <div 
          ref={leftHandleRef}
          className={`clip-handle left ${isResizing === 'start' ? 'active' : ''}`}
          aria-label="Trim start"
          role="slider"
          tabIndex={0}
          data-testid="clip-handle-left"
          data-test-handle="clip-handle"
          data-test-handle-id="clip-handle-left"
          onKeyDown={(e) => {
            const step = 1 / 30;
            if (e.key === 'ArrowLeft') {
              e.preventDefault();
              onResize(clip.id, Math.max(0, clip.start_time - step), clip.end_time);
            } else if (e.key === 'ArrowRight') {
              e.preventDefault();
              onResize(clip.id, Math.min(clip.end_time - MIN_CLIP_DURATION, clip.start_time + step), clip.end_time);
            }
          }}
        />
        <div 
          ref={rightHandleRef}
          className={`clip-handle right ${isResizing === 'end' ? 'active' : ''}`}
          aria-label="Trim end"
          role="slider"
          tabIndex={0}
          data-testid="clip-handle-right"
          data-test-handle="clip-handle"
          data-test-handle-id="clip-handle-right"
          onKeyDown={(e) => {
            const step = 1 / 30;
            if (e.key === 'ArrowLeft') {
              e.preventDefault();
              onResize(clip.id, clip.start_time, Math.max(clip.start_time + MIN_CLIP_DURATION, clip.end_time - step));
            } else if (e.key === 'ArrowRight') {
              e.preventDefault();
              onResize(clip.id, clip.start_time, clip.end_time + step);
            }
          }}
        />
      </div>
      
      <div className="clip-label" data-testid="clip-label">{clip.name}</div>
      {clip.captionText && <div className="clip-caption-preview">{clip.captionText}</div>}
      
      {/* Context menu */}
      {showContextMenu && (
        <div 
          className="clip-context-menu"
          style={{ 
            left: contextMenuPosition.x - clipLeft, 
            top: contextMenuPosition.y 
          }}
          role="menu"
        >
          <div className="menu-item" role="menuitem" onClick={() => { console.log('Copy clip:', clip.id); setShowContextMenu(false); }}>
            <CopyIcon size={14} /> Copy
          </div>
          <div className="menu-item" role="menuitem" onClick={() => { console.log('Split clip at playhead:', clip.id); setShowContextMenu(false); }}>
            <ScissorsIcon size={14} /> Split at Playhead
          </div>
          <div className="menu-item" role="menuitem" onClick={() => { console.log('Duplicate clip:', clip.id); setShowContextMenu(false); }}>
            <CopyIcon size={14} /> Duplicate
          </div>
          <div className="menu-item danger" role="menuitem" onClick={() => { console.log('Delete clip:', clip.id); setShowContextMenu(false); }}>
            <Trash2Icon size={14} /> Delete
          </div>
        </div>
      )}
            </div>
    </div>
  );
}

// Utility function for time formatting
function formatTime(seconds: number): string {
  const mins = Math.floor(seconds / 60);
  const secs = Math.floor(seconds % 60);
  const ms = Math.floor((seconds % 1) * 100);
  return `${mins}:${secs.toString().padStart(2, '0')}.${ms.toString().padStart(2, '0')}`;
}