// Playhead - Vertical playhead line with time display

'use client';

import React from 'react';
import { formatTimecode } from './BottomTimeline';

interface PlayheadProps {
  position: number;
  duration: number;
  zoomLevel: number;
  isPlaying: boolean;
  onSeek: (time: number) => void;
  onKeyDown?: (e: React.KeyboardEvent<HTMLDivElement>) => void;
}

const PIXELS_PER_SECOND_BASE = 100;

export function Playhead({ 
  position, 
  duration, 
  zoomLevel, 
  isPlaying,
  onSeek,
  onKeyDown
}: PlayheadProps) {
  const pixelsPerSecond = zoomLevel * PIXELS_PER_SECOND_BASE;
  const left = position * pixelsPerSecond;

  return (
    <div className="playhead-wrapper" style={{ position: 'relative', left }}>
      <div 
        className={`playhead ${isPlaying ? 'playing' : ''}`}
        role="slider"
        aria-label="Playhead"
        aria-valuemin={0}
        aria-valuemax={duration}
        aria-valuenow={position}
        tabIndex={0}
        onKeyDown={onKeyDown || ((e) => {
          const step = duration / 100;
          if (e.key === 'ArrowLeft') onSeek(Math.max(0, position - step));
          else if (e.key === 'ArrowRight') onSeek(Math.min(duration, position + step));
          else if (e.key === 'Home') onSeek(0);
          else if (e.key === 'End') onSeek(duration);
        })}
      />
      <div className="playhead-visuals" aria-hidden="true" style={{ position: 'absolute', top: 0, left: 0, width: '100%', height: '100%', pointerEvents: 'none' }}>
        <div className="playhead-triangle" />
        <div className="playhead-line" />
        <div className="playhead-time">{formatTimecode(position)}</div>
      </div>
    </div>
  );
}