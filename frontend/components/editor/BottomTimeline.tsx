// BottomTimeline - Timeline with tracks, playhead, zoom controls

'use client';

import React, { useState, useRef, useEffect, useCallback, useMemo } from 'react';
import { useDraftContext } from './DraftProvider';
import type { TimelineClip, TimelineTrack } from '@/types/draft';
import { 
  ZoomInIcon, 
  ZoomOutIcon, 
  PlayIcon, 
  PauseIcon, 
  SkipBackIcon, 
  SkipForwardIcon,
  Volume2Icon,
  VolumeXIcon,
  MaximizeIcon,
  MinimizeIcon,
  PlusIcon,
  MinusIcon,
  Trash2Icon,
  SettingsIcon
} from 'lucide-react';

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

export function BottomTimeline() {
  const { 
    draft,
    tracks, 
    clips, 
    editorState, 
    setPlayheadPosition, 
    setZoomLevel,
    setIsPlaying,
    addTrack,
    removeTrack,
    moveClip,
    reorderTrack,
  } = useDraftContext();

  const [zoomLevel, setZoomLevelLocal] = useState(editorState.zoomLevel);
  const [playheadPosition, setPlayheadPositionLocal] = useState(editorState.playheadPosition);
  const [isPlaying, setIsPlayingLocal] = useState(editorState.isPlaying);
  const [timelineDuration, setTimelineDuration] = useState(60); // Default 60 seconds
  const [showAddTrackMenu, setShowAddTrackMenu] = useState<string | null>(null);
  
  const timelineRef = useRef<HTMLDivElement>(null);
  const playheadRef = useRef<HTMLDivElement>(null);
  const rulerRef = useRef<HTMLDivElement>(null);
  const tracksContainerRef = useRef<HTMLDivElement>(null);
  const animationFrameRef = useRef<number | null>(null);

  // Sync with editor state
  useEffect(() => {
    setZoomLevelLocal(editorState.zoomLevel);
  }, [editorState.zoomLevel]);

  useEffect(() => {
    setPlayheadPositionLocal(editorState.playheadPosition);
  }, [editorState.playheadPosition]);

  useEffect(() => {
    setIsPlayingLocal(editorState.isPlaying);
  }, [editorState.isPlaying]);

  // Calculate timeline duration from clips
  useEffect(() => {
    let maxTime = 60;
    for (const trackClips of Object.values(clips)) {
      for (const clip of trackClips) {
        maxTime = Math.max(maxTime, clip.end_time);
      }
    }
    setTimelineDuration(Math.max(60, Math.ceil(maxTime / 10) * 10)); // Round to nearest 10s
  }, [clips]);

  // Handle playhead animation
  useEffect(() => {
    if (isPlaying) {
      const animate = () => {
        setPlayheadPositionLocal(prev => {
          const newPos = prev + (1 / 60) * (1 / zoomLevel); // Advance based on zoom
          if (newPos >= timelineDuration) {
            setIsPlayingLocal(false);
            setIsPlaying(false);
            return timelineDuration;
          }
          setPlayheadPosition(newPos);
          return newPos;
        });
        animationFrameRef.current = requestAnimationFrame(animate);
      };
      animationFrameRef.current = requestAnimationFrame(animate);
    } else {
      if (animationFrameRef.current) {
        cancelAnimationFrame(animationFrameRef.current);
      }
    }
    return () => {
      if (animationFrameRef.current) {
        cancelAnimationFrame(animationFrameRef.current);
      }
    };
  }, [isPlaying, zoomLevel, timelineDuration, setPlayheadPosition, setIsPlaying]);

  // Handle horizontal scroll sync
  const handleScroll = useCallback((e: React.UIEvent<HTMLDivElement>) => {
    const target = e.currentTarget;
    if (rulerRef.current) {
      rulerRef.current.scrollLeft = target.scrollLeft;
    }
  }, []);

  // Zoom handlers
  const handleZoomIn = () => {
    const newZoom = Math.min(10, zoomLevel * 1.5);
    setZoomLevelLocal(newZoom);
    setZoomLevel(newZoom);
  };

  const handleZoomOut = () => {
    const newZoom = Math.max(0.1, zoomLevel / 1.5);
    setZoomLevelLocal(newZoom);
    setZoomLevel(newZoom);
  };

  const handleZoomReset = () => {
    setZoomLevelLocal(1);
    setZoomLevel(1);
  };

  // Playback handlers
  const handlePlayPause = () => {
    const newPlaying = !isPlaying;
    setIsPlayingLocal(newPlaying);
    setIsPlaying(newPlaying);
  };

  const handleStop = () => {
    setIsPlayingLocal(false);
    setIsPlaying(false);
    setPlayheadPositionLocal(0);
    setPlayheadPosition(0);
  };

  const handleSeek = (time: number) => {
    setPlayheadPositionLocal(time);
    setPlayheadPosition(time);
  };

  // Timeline click to seek
  const handleRulerClick = (e: React.MouseEvent<HTMLDivElement>) => {
    if (!rulerRef.current) return;
    const rect = rulerRef.current.getBoundingClientRect();
    const clickX = e.clientX - rect.left + rulerRef.current.scrollLeft;
    const time = (clickX / (zoomLevel * 100)) * timelineDuration; // 100px per second at zoom 1
    handleSeek(Math.max(0, Math.min(timelineDuration, time)));
  };

  const handleTrackAreaClick = (e: React.MouseEvent<HTMLDivElement>, trackId: string) => {
    if (e.target !== e.currentTarget) return; // Only handle clicks on empty track area
    const rect = e.currentTarget.getBoundingClientRect();
    const clickX = e.clientX - rect.left + e.currentTarget.scrollLeft;
    const time = (clickX / (zoomLevel * 100)) * timelineDuration;
    handleSeek(Math.max(0, Math.min(timelineDuration, time)));
  };

  // Clip drag handlers
  const handleClipDragStart = (e: React.DragEvent, clip: TimelineClip) => {
    e.dataTransfer.setData('clipId', clip.id);
    e.dataTransfer.setData('trackId', clip.track_id);
    e.dataTransfer.effectAllowed = 'move';
  };

  const handleClipDragOver = (e: React.DragEvent) => {
    e.preventDefault();
    e.dataTransfer.dropEffect = 'move';
  };

  const handleClipDrop = (e: React.DragEvent, targetTrackId: string) => {
    e.preventDefault();
    const clipId = e.dataTransfer.getData('clipId');
    const sourceTrackId = e.dataTransfer.getData('trackId');
    
    if (!clipId || !targetTrackId) return;
    
    // Calculate drop time
    const target = e.currentTarget as HTMLElement;
    const rect = target.getBoundingClientRect();
    const dropX = e.clientX - rect.left + target.scrollLeft;
    const dropTime = (dropX / (zoomLevel * 100)) * timelineDuration;
    
    // Find clip to get its duration
    let clipDuration = 5;
    let existingStartTime = 0;
    for (const trackClips of Object.values(clips)) {
      const clip = trackClips.find(c => c.id === clipId);
      if (clip) {
        clipDuration = clip.end_time - clip.start_time;
        existingStartTime = clip.start_time;
        break;
      }
    }
    
    const newStartTime = Math.max(0, Math.min(timelineDuration - clipDuration, dropTime));
    
    if (sourceTrackId !== targetTrackId || newStartTime !== existingStartTime) {
      moveClip(clipId, targetTrackId, newStartTime);
    }
  };

  // Track reorder handlers
  const handleTrackDragStart = (e: React.DragEvent, track: TimelineTrack) => {
    e.dataTransfer.setData('trackId', track.id);
    e.dataTransfer.setData('trackIndex', track.track_index.toString());
    e.dataTransfer.effectAllowed = 'move';
  };

  const handleTrackDragOver = (e: React.DragEvent) => {
    e.preventDefault();
    e.dataTransfer.dropEffect = 'move';
  };

  const handleTrackDrop = (e: React.DragEvent, targetTrack: TimelineTrack) => {
    e.preventDefault();
    const sourceTrackId = e.dataTransfer.getData('trackId');
    const sourceIndex = parseInt(e.dataTransfer.getData('trackIndex'), 10);
    
    if (!sourceTrackId || sourceTrackId === targetTrack.id) return;
    
    if (draft) {
      reorderTrack(draft.id, sourceTrackId, targetTrack.track_index);
    }
  };

  // Render time ruler
  const renderRuler = useMemo(() => {
    const marks = [];
    const pixelsPerSecond = zoomLevel * 100;
    const totalPixels = timelineDuration * pixelsPerSecond;
    const majorInterval = getMajorInterval(timelineDuration, zoomLevel);
    
    for (let t = 0; t <= timelineDuration; t += majorInterval) {
      const x = t * pixelsPerSecond;
      marks.push(
        <div key={t} className="ruler-mark major" style={{ left: x }}>
          <span className="ruler-time" aria-hidden="true">{formatTime(t)}</span>
          <div className="ruler-line major" aria-hidden="true" />
        </div>
      );
      
      // Minor marks
      const minorCount = getMinorCount(majorInterval);
      for (let m = 1; m < minorCount; m++) {
        const minorTime = t + (majorInterval / minorCount) * m;
        if (minorTime > timelineDuration) break;
        const minorX = minorTime * pixelsPerSecond;
        marks.push(
          <div key={`minor-${minorTime}`} className="ruler-mark minor" style={{ left: minorX }} aria-hidden="true">
            <div className="ruler-line minor" aria-hidden="true" />
          </div>
        );
      }
    }
    
    return marks;
  }, [timelineDuration, zoomLevel]);

  // Render tracks
  const sortedTracks = useMemo(() => 
    [...tracks].sort((a, b) => a.track_index - b.track_index), 
  [tracks]);

  return (
    <div className="bottom-timeline" role="region" aria-label="Timeline" ref={timelineRef}>
      {/* Timeline Toolbar */}
      <div className="timeline-toolbar" role="toolbar" aria-label="Timeline controls">
        <div className="toolbar-group playback" style={{ display: 'flex', gap: '8px' }}>
          <button 
            className="tool-button" 
            onClick={handleStop}
            aria-label="Stop"
            title="Stop (Space)"
          >
            <SkipBackIcon size={24} />
          </button>
          <button 
            className={`tool-button ${isPlaying ? 'playing' : ''}`}
            onClick={handlePlayPause}
            aria-label={isPlaying ? 'Pause' : 'Play'}
            title={isPlaying ? 'Pause (Space)' : 'Play (Space)'}
          >
            {isPlaying ? <PauseIcon size={24} /> : <PlayIcon size={24} />}
          </button>
          <button 
            className="tool-button" 
            onClick={() => handleSeek(0)}
            aria-label="Go to Start"
            title="Go to Start (Home)"
          >
            <SkipBackIcon size={24} />
          </button>
        </div>

        <div className="toolbar-divider" role="separator" />

        <div className="toolbar-group timecode">
          <input
            type="text"
            value={formatTimecode(playheadPosition)}
            onChange={(e) => {
              const time = parseTimecode(e.target.value);
              if (time !== null) handleSeek(time);
            }}
            onBlur={(e) => {
              const time = parseTimecode(e.target.value);
              if (time !== null) handleSeek(time);
            }}
            className="timecode-input"
            aria-label="Current timecode"
            title="Click to edit timecode"
          />
          <span className="duration-label">/ {formatTimecode(timelineDuration)}</span>
        </div>

        <div className="toolbar-divider" role="separator" />

        <div className="toolbar-group zoom">
          <button className="tool-button" onClick={handleZoomOut} aria-label="Zoom Out" title="Zoom Out (-)">
            <ZoomOutIcon size={24} />
          </button>
          <div className="zoom-slider-container">
            <input
              type="range"
              min={0.1}
              max={10}
              step={0.1}
              value={zoomLevel}
              onChange={(e) => {
                const newZoom = parseFloat(e.target.value);
                setZoomLevelLocal(newZoom);
                setZoomLevel(newZoom);
              }}
              className="zoom-slider"
              aria-label="Zoom level"
            />
          </div>
          <button className="tool-button" onClick={handleZoomIn} aria-label="Zoom In" title="Zoom In (=)">
            <ZoomInIcon size={24} />
          </button>
          <button className="tool-button" onClick={handleZoomReset} aria-label="Reset Zoom" title="Reset Zoom (\\\)">
            <span className="zoom-value">{Math.round(zoomLevel * 100)}%</span>
          </button>
        </div>

        <div className="toolbar-divider" role="separator" />

        <div className="toolbar-group tracks">
          <button className="tool-button add-track" onClick={() => setShowAddTrackMenu('video')} aria-label="Add Video Track">
            <PlusIcon size={24} />
            <span>Video</span>
          </button>
          <button className="tool-button add-track" onClick={() => setShowAddTrackMenu('audio')} aria-label="Add Audio Track">
            <PlusIcon size={24} />
            <span>Audio</span>
          </button>
          <button className="tool-button add-track" onClick={() => setShowAddTrackMenu('captions')} aria-label="Add Caption Track">
            <PlusIcon size={24} />
            <span>Captions</span>
          </button>
        </div>
      </div>

      {/* Timeline Ruler & Tracks Area */}
      <div className="timeline-main" onScroll={handleScroll}>
        {/* Time Ruler */}
        <div ref={rulerRef} className="timeline-ruler-wrapper" style={{ width: timelineDuration * zoomLevel * 100, position: 'relative' }}
          onClick={handleRulerClick}
        >
          <div 
            className="timeline-ruler"
            role="slider"
            aria-label="Timeline ruler"
            aria-valuemin={0}
            aria-valuemax={timelineDuration}
            aria-valuenow={playheadPosition}
            tabIndex={0}
            onKeyDown={(e) => {
              const step = timelineDuration / 100;
              if (e.key === 'ArrowLeft') handleSeek(Math.max(0, playheadPosition - step));
              else if (e.key === 'ArrowRight') handleSeek(Math.min(timelineDuration, playheadPosition + step));
              else if (e.key === 'Home') handleSeek(0);
              else if (e.key === 'End') handleSeek(timelineDuration);
            }}
          />
          <div className="ruler-visuals" aria-hidden="true" style={{ position: 'absolute', top: 0, left: 0, width: '100%', height: '100%', pointerEvents: 'none' }}>
            {renderRuler}
            
            {/* Playhead */}
            <div className="playhead-wrapper" style={{ position: 'absolute', top: 0, left: 0, width: '100%', height: '100%', pointerEvents: 'none' }}>
              <div ref={playheadRef} className="playhead" style={{ left: playheadPosition * zoomLevel * 100 }} />
              <div className="playhead-triangle" />
              <div className="playhead-line" />
              <div className="playhead-time">{formatTimecode(playheadPosition)}</div>
            </div>
          </div>
        </div>

        {/* Tracks Container */}
        <div 
          className="timeline-tracks" 
          ref={tracksContainerRef}
          style={{ width: timelineDuration * zoomLevel * 100 }}
          onScroll={handleScroll}
        >
          {sortedTracks.map((track, index) => (
            <TimelineTrackComponent
              key={track.id}
              track={track}
              clips={clips[track.id] || []}
              zoomLevel={zoomLevel}
              timelineDuration={timelineDuration}
              playheadPosition={playheadPosition}
              isPlaying={isPlaying}
              onClipDragStart={handleClipDragStart}
              onClipDragOver={handleClipDragOver}
              onClipDrop={handleClipDrop}
              onTrackDragStart={handleTrackDragStart}
              onTrackDragOver={handleTrackDragOver}
              onTrackDrop={handleTrackDrop}
              onSeek={handleSeek}
              onRemoveTrack={removeTrack}
              onMoveClip={moveClip}
            />
          ))}
          
          {/* Drop zone for new tracks */}
          <div 
            className="track-drop-zone"
            onDragOver={handleTrackDragOver}
            onDrop={(e) => {
              e.preventDefault();
              const sourceTrackId = e.dataTransfer.getData('trackId');
              if (sourceTrackId) {
                if (draft) reorderTrack(draft.id, sourceTrackId, sortedTracks.length);
              }
            }}
          />
        </div>
      </div>

      {/* Add Track Menu */}
      {showAddTrackMenu && (
        <div className="add-track-menu" role="menu" aria-label="Add track">
          <div className="menu-item" role="menuitem" onClick={() => { addTrack({ name: 'Video Track', type: 'video', track_index: tracks.length, height: 80, is_locked: false, is_muted: false, is_solo: false, color: '#3B82F6', draft_id: draft?.id ?? '', created_at: new Date().toISOString(), updated_at: new Date().toISOString() }); setShowAddTrackMenu(null); }}>
            <span className="track-type-indicator video" />
            Add Video Track
          </div>
          <div className="menu-item" role="menuitem" onClick={() => { addTrack({ name: 'Audio Track', type: 'audio', track_index: tracks.length, height: 60, is_locked: false, is_muted: false, is_solo: false, color: '#EF4444', draft_id: draft?.id ?? '', created_at: new Date().toISOString(), updated_at: new Date().toISOString() }); setShowAddTrackMenu(null); }}>
            <span className="track-type-indicator audio" />
            Add Audio Track
          </div>
          <div className="menu-item" role="menuitem" onClick={() => { addTrack({ name: 'Caption Track', type: 'captions', track_index: tracks.length, height: 50, is_locked: false, is_muted: false, is_solo: false, color: '#10B981', draft_id: draft?.id ?? '', created_at: new Date().toISOString(), updated_at: new Date().toISOString() }); setShowAddTrackMenu(null); }}>
            <span className="track-type-indicator captions" />
            Add Caption Track
          </div>
          <div className="menu-item" role="menuitem" onClick={() => { addTrack({ name: 'B-Roll Track', type: 'broll', track_index: tracks.length, height: 60, is_locked: false, is_muted: false, is_solo: false, color: '#F59E0B', draft_id: draft?.id ?? '', created_at: new Date().toISOString(), updated_at: new Date().toISOString() }); setShowAddTrackMenu(null); }}>
            <span className="track-type-indicator broll" />
            Add B-Roll Track
          </div>
          <div className="menu-item" role="menuitem" onClick={() => { addTrack({ name: 'Effects Track', type: 'effects', track_index: tracks.length, height: 50, is_locked: false, is_muted: false, is_solo: false, color: '#8B5CF6', draft_id: draft?.id ?? '', created_at: new Date().toISOString(), updated_at: new Date().toISOString() }); setShowAddTrackMenu(null); }}>
            <span className="track-type-indicator effects" />
            Add Effects Track
          </div>
        </div>
      )}
    </div>
  );
}

// Track Component
function TimelineTrackComponent({
  track,
  clips,
  zoomLevel,
  timelineDuration,
  playheadPosition,
  isPlaying,
  onClipDragStart,
  onClipDragOver,
  onClipDrop,
  onTrackDragStart,
  onTrackDragOver,
  onTrackDrop,
  onSeek,
  onRemoveTrack,
  onMoveClip,
}: {
  track: TimelineTrack;
  clips: TimelineClip[];
  zoomLevel: number;
  timelineDuration: number;
  playheadPosition: number;
  isPlaying: boolean;
  onClipDragStart: (e: React.DragEvent, clip: TimelineClip) => void;
  onClipDragOver: (e: React.DragEvent) => void;
  onClipDrop: (e: React.DragEvent, trackId: string) => void;
  onTrackDragStart: (e: React.DragEvent, track: TimelineTrack) => void;
  onTrackDragOver: (e: React.DragEvent) => void;
  onTrackDrop: (e: React.DragEvent, targetTrack: TimelineTrack) => void;
  onSeek: (time: number) => void;
  onRemoveTrack: (trackId: string) => void;
  onMoveClip: (clipId: string, newTrackId: string, newStartTime: number) => Promise<TimelineClip | null>;
}) {
  const [showMenu, setShowMenu] = useState(false);
  const trackColor = TRACK_COLORS[track.type];
  const trackHeight = TRACK_HEIGHTS[track.type];
  const pixelsPerSecond = zoomLevel * 100;

  const handleTrackClick = (e: React.MouseEvent) => {
    if (e.target === e.currentTarget) {
      const rect = e.currentTarget.getBoundingClientRect();
      const clickX = e.clientX - rect.left + e.currentTarget.scrollLeft;
      const time = (clickX / pixelsPerSecond);
      onSeek(Math.max(0, Math.min(timelineDuration, time)));
    }
  };

  const handleRemoveTrack = (e: React.MouseEvent) => {
    e.stopPropagation();
    if (window.confirm(`Remove track "${track.name}"?`)) {
      onRemoveTrack(track.id);
    }
  };

  const handleAddClip = (e: React.MouseEvent) => {
    e.stopPropagation();
    // Would open asset picker
    console.log('Add clip to track:', track.id);
  };

  return (
    <div 
      className={`timeline-track ${track.is_muted ? 'muted' : ''} ${track.is_locked ? 'locked' : ''}`}
      style={{ height: trackHeight }}
      draggable={true}
      onDragStart={(e) => onTrackDragStart(e, track)}
      onDragOver={onTrackDragOver}
      onDrop={(e) => onTrackDrop(e, track)}
    >
      {/* Track Header */}
      <div className="track-header" role="heading" aria-level={3}>
        <div className="track-type-indicator" style={{ backgroundColor: trackColor }} />
        
        <div className="track-info">
          <input
            type="text"
            value={track.name}
            onChange={(e) => console.log('Rename track:', e.target.value)}
            onBlur={(e) => console.log('Save track name:', e.target.value)}
            className="track-name-input"
            disabled={track.is_locked}
          />
          <div className="track-controls">
            <button
              className={`track-button ${track.is_muted ? 'active' : ''}`}
              onClick={(e) => { e.stopPropagation(); console.log('Toggle mute:', track.id); }}
              aria-label={track.is_muted ? 'Unmute track' : 'Mute track'}
              aria-pressed={track.is_muted}
              title={track.is_muted ? 'Unmute' : 'Mute'}
            >
              {track.type === 'audio' ? (
                track.is_muted ? <VolumeXIcon size={14} /> : <Volume2Icon size={14} />
              ) : (
                <span className="track-visibility-indicator" />
              )}
            </button>
            <button
              className={`track-button ${track.is_locked ? 'active' : ''}`}
              onClick={(e) => { e.stopPropagation(); console.log('Toggle lock:', track.id); }}
              aria-label={track.is_locked ? 'Unlock track' : 'Lock track'}
              aria-pressed={track.is_locked}
              title={track.is_locked ? 'Unlock' : 'Lock'}
            >
              <SettingsIcon size={14} />
            </button>
            <button
              className="track-button danger"
              onClick={handleRemoveTrack}
              aria-label="Remove track"
              title="Remove Track"
            >
              <Trash2Icon size={14} />
            </button>
          </div>
        </div>
        
        <button
          className="track-add-clip"
          onClick={handleAddClip}
          aria-label="Add clip to track"
          title="Add Clip"
        >
          <PlusIcon size={16} />
        </button>
      </div>

      {/* Track Content */}
      <div 
        className="track-content"
        style={{ height: trackHeight - 40 }}
        onClick={handleTrackClick}
        onDragOver={onClipDragOver}
        onDrop={(e) => onClipDrop(e, track.id)}
      >
        {/* Track background grid */}
        <div className="track-grid">
          {Array.from({ length: Math.ceil(timelineDuration) }, (_, i) => (
            <div key={i} className="grid-line" style={{ left: i * pixelsPerSecond }} />
          ))}
        </div>

        {/* Clips */}
        {clips.map(clip => (
          <TimelineClipComponent
            key={clip.id}
            clip={clip}
            track={track}
            zoomLevel={zoomLevel}
            pixelsPerSecond={pixelsPerSecond}
            isPlaying={isPlaying}
            playheadPosition={playheadPosition}
            onDragStart={onClipDragStart}
            onClick={(e) => { e.stopPropagation(); console.log('Select clip:', clip.id); }}
          />
        ))}

        {/* Empty drop indicator */}
        {clips.length === 0 && (
          <div className="track-empty-indicator">
            <span>Drop clips here</span>
          </div>
        )}
      </div>
    </div>
  );
}

// Clip Component
function TimelineClipComponent({
  clip,
  track,
  zoomLevel,
  pixelsPerSecond,
  isPlaying,
  playheadPosition,
  onDragStart,
  onClick,
}: {
  clip: TimelineClip;
  track: TimelineTrack;
  zoomLevel: number;
  pixelsPerSecond: number;
  isPlaying: boolean;
  playheadPosition: number;
  onDragStart: (e: React.DragEvent, clip: TimelineClip) => void;
  onClick: (e: React.MouseEvent) => void;
}) {
  const clipWidth = (clip.end_time - clip.start_time) * pixelsPerSecond;
    const clipLeft = clip.start_time * pixelsPerSecond;
  const trackColor = TRACK_COLORS[track.type];
    const isActive = playheadPosition >= clip.start_time && playheadPosition <= clip.end_time;

  // Thumbnail or waveform
  const renderClipContent = () => {
    if (clip.thumbnailUrl) {
      return (
        <img 
          src={clip.thumbnailUrl} 
          alt="" 
          className="clip-thumbnail"
          style={{ width: clipWidth, height: '100%' }}
        />
      );
    }
    
    if (track.type === 'audio' && clip.waveformData) {
      const waveformData = clip.waveformData;
      return (
        <div className="clip-waveform" style={{ width: clipWidth }}>
          {waveformData.map((value, i) => (
            <div 
              key={i} 
              className="waveform-bar"
              style={{ 
                height: `${value * 100}%`,
                left: `${(i / waveformData.length) * 100}%`,
              }} 
            />
          ))}
        </div>
      );
    }
    
    if (track.type === 'captions' && clip.captionText) {
      return (
        <div className="clip-caption-text" style={{ width: clipWidth }}>
          {clip.captionText}
        </div>
      );
    }
    
    return (
      <div className="clip-placeholder" style={{ width: clipWidth, backgroundColor: trackColor }}>
        {clip.name}
      </div>
    );
  };

  return (
    <div
      className={`timeline-clip ${track.type} ${isActive ? 'active' : ''}`}
      style={{ 
        left: clipLeft, 
        width: Math.max(clipWidth, 20),
        borderColor: trackColor,
      }}
      draggable={!track.is_locked}
      onDragStart={(e) => onDragStart(e, clip)}
      onClick={onClick}
      role="button"
      tabIndex={0}
      onKeyDown={(e) => {
        if (e.key === 'Enter' || e.key === ' ') {
          e.preventDefault();
          onClick(e as any);
        }
      }}
      aria-label={`Clip: ${clip.name}, ${formatTime(clip.start_time)} to ${formatTime(clip.end_time)}`}
    >
      <div className="clip-content">
        {renderClipContent()}
      </div>
      <div className="clip-handles">
        <div className="clip-handle left" />
        <div className="clip-handle right" />
      </div>
      <div className="clip-label">{clip.name}</div>
      {clip.captionText && <div className="clip-caption-preview">{clip.captionText}</div>}
    </div>
  );
}

// Utility functions
function getMajorInterval(duration: number, zoom: number): number {
  const targetPixels = 100; // Target ~100px between major marks
  const interval = targetPixels / (zoom * 100);
  
  // Snap to nice intervals
  const niceIntervals = [0.5, 1, 2, 5, 10, 15, 30, 60, 120, 300, 600];
  return niceIntervals.find(i => i >= interval) || 60;
}

function getMinorCount(majorInterval: number): number {
  if (majorInterval <= 1) return 10;
  if (majorInterval <= 5) return 5;
  if (majorInterval <= 10) return 10;
  if (majorInterval <= 30) return 6;
  if (majorInterval <= 60) return 10;
  return 4;
}

function formatTime(seconds: number): string {
  const mins = Math.floor(seconds / 60);
  const secs = Math.floor(seconds % 60);
  const ms = Math.floor((seconds % 1) * 100);
  return `${mins}:${secs.toString().padStart(2, '0')}.${ms.toString().padStart(2, '0')}`;
}

function formatTimecode(seconds: number): string {
  const hours = Math.floor(seconds / 3600);
  const mins = Math.floor((seconds % 3600) / 60);
  const secs = Math.floor(seconds % 60);
  const frames = Math.floor((seconds % 1) * 30); // 30fps
  return `${hours.toString().padStart(2, '0')}:${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}:${frames.toString().padStart(2, '0')}`;
}

function parseTimecode(timecode: string): number | null {
  const parts = timecode.split(':');
  if (parts.length !== 4) return null;
  
  const hours = parseInt(parts[0]) || 0;
  const mins = parseInt(parts[1]) || 0;
  const secs = parseInt(parts[2]) || 0;
  const frames = parseInt(parts[3]) || 0;
  
  return hours * 3600 + mins * 60 + secs + frames / 30;
}