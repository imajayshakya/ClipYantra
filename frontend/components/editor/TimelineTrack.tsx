// TimelineTrack - Single track with header, clips, drop zones, ruler

'use client';

import React, { useState, useCallback, useMemo } from 'react';
import { 
  Volume2Icon, 
  VolumeXIcon, 
  LockIcon, 
  UnlockIcon, 
  Trash2Icon, 
  PlusIcon,
  MoreVertical,
  Mic,
  Eye,
  EyeOff
} from 'lucide-react';
import { useDraggable, useDroppable } from '@dnd-kit/core';
import { CSS } from '@dnd-kit/utilities';
import { TimelineClipComponent } from '@/components/editor/TimelineClip';
import type { TimelineTrack as TimelineTrackType, TimelineClip as TimelineClipType } from '@/types/draft';

const TRACK_HEIGHTS = {
  video: 80,
  audio: 60,
  captions: 50,
  broll: 60,
  effects: 50,
};

const TRACK_COLORS = {
  video: '#3B82F6',
  audio: '#EF4444',
  captions: '#10B981',
  broll: '#F59E0B',
  effects: '#8B5CF6',
};

interface TimelineTrackProps {
  track: TimelineTrackType;
  clips: TimelineClipType[];
  zoomLevel: number;
  duration: number;
  playheadPosition: number;
  isPlaying: boolean;
  selectedClipIds: string[];
  selectedTrackIds: string[];
  onClipSelect: (clipId: string, multiSelect?: boolean) => void;
  onClipDragStart: (clipId: string) => void;
  onClipDragEnd: (clipId: string, newTrackId: string, newStartTime: number) => void;
  onClipResize: (clipId: string, newStartTime: number, newEndTime: number) => void;
  onTrackMuteToggle: (trackId: string) => void;
  onTrackSoloToggle: (trackId: string) => void;
  onTrackLockToggle: (trackId: string) => void;
  onTrackHeightChange: (trackId: string, height: number) => void;
  onTrackRemove: (trackId: string) => void;
  onAddClip: (trackId: string, startTime: number) => void;
  onSeek: (time: number) => void;
  onTrackDragStart: (trackId: string) => void;
  onTrackDragEnd: (trackId: string, newIndex: number) => void;
}

const PIXELS_PER_SECOND_BASE = 100;

export function TimelineTrack({ 
  track, 
  clips, 
  zoomLevel, 
  duration, 
  playheadPosition, 
  isPlaying,
  selectedClipIds,
  selectedTrackIds,
  onClipSelect,
  onClipDragStart,
  onClipDragEnd,
  onClipResize,
  onTrackMuteToggle,
  onTrackSoloToggle,
  onTrackLockToggle,
  onTrackHeightChange,
  onTrackRemove,
  onAddClip,
  onSeek,
  onTrackDragStart,
  onTrackDragEnd,
}: TimelineTrackProps) {
  const [showMenu, setShowMenu] = useState(false);
  const [isDragging, setIsDragging] = useState(false);
  
  const trackColor = TRACK_COLORS[track.type];
  const trackHeight = TRACK_HEIGHTS[track.type];
  const pixelsPerSecond = zoomLevel * PIXELS_PER_SECOND_BASE;
  const isSelected = selectedTrackIds.includes(track.id);
  const isMuted = track.is_muted;
  const isSolo = track.is_solo;
  const isLocked = track.is_locked;

  // Track drag for reordering
  const trackDrop = useDroppable({
    id: `track-drop-${track.id}`,
    data: { trackId: track.id },
    disabled: false,
  });

  const trackDrag = useDraggable({
    id: `track-drag-${track.id}`,
    data: { trackId: track.id, trackIndex: track.track_index },
    disabled: false,
  });

  const isTrackDragging = trackDrag.isDragging;

  // Clip drop zone
  const clipDrop = useDroppable({
    id: `clip-drop-${track.id}`,
    data: { trackId: track.id },
    disabled: false,
  });

  const isClipDropOver = clipDrop.isOver;

  const trackRef = React.useRef<HTMLDivElement>(null);
  const headerRef = React.useRef<HTMLDivElement>(null);

  // Attach refs
  const combinedRef = useCallback((node: HTMLDivElement | null) => {
    if (node) {
      trackDrop.setNodeRef(node);
      trackDrag.setNodeRef(node);
      clipDrop.setNodeRef(node);
      trackRef.current = node;
    }
  }, [trackDrop, trackDrag, clipDrop]);

  // Handle track header click
  const handleHeaderClick = (e: React.MouseEvent) => {
    if (e.target === e.currentTarget || (e.target as HTMLElement).classList.contains('track-info')) {
      // Click on empty header area - could select track
    }
  };

  // Handle track content click (empty area)
  const handleContentClick = (e: React.MouseEvent) => {
    if (e.target === e.currentTarget) {
      const rect = e.currentTarget.getBoundingClientRect();
      const clickX = e.clientX - rect.left + e.currentTarget.scrollLeft;
      const time = clickX / pixelsPerSecond;
      onSeek(Math.max(0, Math.min(duration, time)));
    }
  };

  // Handle track header drag start
  const handleTrackDragStart = (e: React.MouseEvent) => {
    if (e.button !== 0) return;
    if ((e.target as HTMLElement).closest('.track-button')) return;
    if ((e.target as HTMLElement).closest('.track-name-input')) return;
    
    onTrackDragStart(track.id);
    setIsDragging(true);
  };

  // Grid lines
  const gridLines = useMemo(() => {
    const lines: React.ReactNode[] = [];
    const interval = 1; // 1 second grid
    const count = Math.ceil(duration / interval);
    
    for (let i = 0; i <= count; i++) {
      const x = i * interval * pixelsPerSecond;
      lines.push(
        <div 
          key={i} 
          className="grid-line" 
          style={{ left: x }} 
          data-testid="grid-line"
        />
      );
    }
    return lines;
  }, [duration, pixelsPerSecond]);

  // Playhead position on this track
  const playheadLeft = playheadPosition * pixelsPerSecond;

  return (
    <div 
      ref={combinedRef}
      className={`timeline-track ${isMuted ? 'muted' : ''} ${isSolo ? 'solo' : ''} ${isLocked ? 'locked' : ''} ${isSelected ? 'selected' : ''} ${isClipDropOver ? 'drop-over' : ''} ${isTrackDragging ? 'dragging' : ''}`}
      style={{ height: trackHeight, borderLeftColor: trackColor }}
      data-track-id={track.id}
      data-track-type={track.type}
      data-testid="timeline-track"
    >
      {/* Track Header */}
      <div 
        ref={headerRef}
        className="track-header" 
        role="heading" 
        aria-level={3}
        onMouseDown={handleTrackDragStart}
        onClick={handleHeaderClick}
        draggable={!isLocked}
      >
        <div 
          className="track-type-indicator" 
          style={{ backgroundColor: trackColor }}
          title={track.type}
          data-testid="track-type-indicator"
        />
        
        <div className="track-info">
          <input
            type="text"
            value={track.name}
            onChange={(e) => {
              e.stopPropagation();
              // Track rename would be dispatched here
              console.log('Rename track:', track.id, e.target.value);
            }}
            onBlur={(e) => {
              e.stopPropagation();
              console.log('Save track name:', track.id, e.target.value);
            }}
            className="track-name-input"
            disabled={isLocked}
            aria-label="Track name"
          />
          <div className="track-controls">
            {/* Mute/Solo buttons */}
            <button
              className={`track-button ${isMuted ? 'active muted' : ''} ${isSolo ? 'active solo' : ''}`}
              onClick={(e) => { e.stopPropagation(); onTrackMuteToggle(track.id); }}
              aria-label={isMuted ? 'Unmute track' : 'Mute track'}
              aria-pressed={isMuted}
              title={isMuted ? 'Unmute (M)' : 'Mute (M)'}
            >
              {track.type === 'audio' ? (
                isMuted ? <VolumeXIcon size={14} /> : <Volume2Icon size={14} />
              ) : (
                isMuted ? <EyeOff size={14} /> : <Eye size={14} />
              )}
            </button>
            
            <button
              className={`track-button ${isSolo ? 'active solo' : ''}`}
              onClick={(e) => { e.stopPropagation(); onTrackSoloToggle(track.id); }}
              aria-label={isSolo ? 'Unsolo track' : 'Solo track'}
              aria-pressed={isSolo}
              title={isSolo ? 'Unsolo (S)' : 'Solo (S)'}
            >
              <Mic size={14} />
            </button>
            
            {/* Lock button */}
            <button
              className={`track-button ${isLocked ? 'active locked' : ''}`}
              onClick={(e) => { e.stopPropagation(); onTrackLockToggle(track.id); }}
              aria-label={isLocked ? 'Unlock track' : 'Lock track'}
              aria-pressed={isLocked}
              title={isLocked ? 'Unlock (L)' : 'Lock (L)'}
            >
              {isLocked ? <LockIcon size={14} /> : <UnlockIcon size={14} />}
            </button>
            
            {/* More menu */}
            <button
              className="track-button"
              onClick={(e) => { e.stopPropagation(); setShowMenu(!showMenu); }}
              aria-label="Track options"
              aria-expanded={showMenu}
              aria-haspopup="menu"
            >
                            <MoreVertical size={14} />
            </button>
            
            {/* Remove track */}
            <button
              className="track-button danger"
              onClick={(e) => { e.stopPropagation(); onTrackRemove(track.id); }}
              aria-label="Remove track"
              title="Remove Track"
            >
              <Trash2Icon size={14} />
            </button>
          </div>
        </div>
        
        {/* Add clip button */}
        <button
          className="track-add-clip"
          onClick={(e) => { e.stopPropagation(); onAddClip(track.id, playheadPosition); }}
          aria-label="Add clip to track"
          title="Add Clip at Playhead"
          disabled={isLocked}
        >
          <PlusIcon size={16} />
        </button>
      </div>

      {/* Track Content */}
      <div 
        className="track-content"
        style={{ height: trackHeight - 40 }}
        onClick={handleContentClick}
        data-testid="track-content"
      >
        {/* Track background grid */}
        <div className="track-grid">
          {gridLines}
        </div>

        {/* Playhead line on track */}
        <div 
          className="track-playhead-line"
          style={{ left: playheadLeft }}
          aria-hidden="true"
        />

        {/* Clips */}
        {clips.map(clip => {
          const isSelected = selectedClipIds.includes(clip.id);
          const clipWidth = (clip.end_time - clip.start_time) * pixelsPerSecond;
          const clipLeft = clip.start_time * pixelsPerSecond;
          
          return (
            <TimelineClipComponent
              key={clip.id}
              clip={clip}
              track={track}
              zoomLevel={zoomLevel}
              pixelsPerSecond={pixelsPerSecond}
              isPlaying={isPlaying}
              playheadPosition={playheadPosition}
              isSelected={isSelected}
              isActive={playheadPosition >= clip.start_time && playheadPosition <= clip.end_time}
              onDragStart={onClipDragStart}
              onDragEnd={onClipDragEnd}
              onResize={onClipResize}
              onClick={(e, multiSelect) => { e.stopPropagation(); onClipSelect(clip.id, multiSelect); }}
            />
          );
        })}

        {/* Empty drop indicator */}
        {clips.length === 0 && (
          <div className="track-empty-indicator">
            <span>Drop clips here</span>
          </div>
        )}
      </div>

      {/* Track options menu */}
      {showMenu && (
        <div className="track-menu" role="menu" aria-label="Track options">
          <div className="menu-item" role="menuitem" onClick={() => { console.log('Duplicate track'); setShowMenu(false); }}>
            <PlusIcon size={14} /> Duplicate Track
          </div>
          <div className="menu-item" role="menuitem" onClick={() => { console.log('Clear track'); setShowMenu(false); }}>
            <Trash2Icon size={14} /> Clear Track
          </div>
          <div className="menu-item" role="menuitem" onClick={() => { console.log('Track properties'); setShowMenu(false); }}>
                      <MoreVertical size={14} /> Properties
          </div>
        </div>
      )}
    </div>
  );
}