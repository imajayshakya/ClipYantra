// TimelineRuler - Time ruler with zoom, markers, playhead

'use client';

import React, { useMemo } from 'react';
import { formatTimecode } from './BottomTimeline';

interface TimelineRulerProps {
  duration: number;
  zoomLevel: number;
  playheadPosition: number;
  onSeek: (time: number) => void;
  onKeyDown?: (e: React.KeyboardEvent<HTMLDivElement>) => void;
}

const PIXELS_PER_SECOND_BASE = 100;

export function TimelineRuler({ 
  duration, 
  zoomLevel, 
  playheadPosition, 
  onSeek,
  onKeyDown 
}: TimelineRulerProps) {
  const pixelsPerSecond = zoomLevel * PIXELS_PER_SECOND_BASE;
  const totalWidth = duration * pixelsPerSecond;

  const rulerMarks = useMemo(() => {
    const marks: React.ReactNode[] = [];
    const majorInterval = getMajorInterval(duration, zoomLevel);
    
    for (let t = 0; t <= duration; t += majorInterval) {
      const x = t * pixelsPerSecond;
      marks.push(
        <div key={t} className="ruler-mark major" style={{ left: x }}>
          <span className="ruler-time" aria-hidden="true">{formatTimecode(t)}</span>
          <div className="ruler-line major" aria-hidden="true" />
        </div>
      );
      
      // Minor marks
      const minorCount = getMinorCount(majorInterval);
      for (let m = 1; m < minorCount; m++) {
        const minorTime = t + (majorInterval / minorCount) * m;
        if (minorTime > duration) break;
        const minorX = minorTime * pixelsPerSecond;
        marks.push(
          <div key={`minor-${minorTime}`} className="ruler-mark minor" style={{ left: minorX }} aria-hidden="true">
            <div className="ruler-line minor" aria-hidden="true" />
          </div>
        );
      }
    }
    
    return marks;
  }, [duration, zoomLevel, pixelsPerSecond]);

  const handleClick = (e: React.MouseEvent<HTMLDivElement>) => {
    const target = e.currentTarget;
    const clickX = e.clientX - target.getBoundingClientRect().left + target.scrollLeft;
    const time = clickX / pixelsPerSecond;
    onSeek(Math.max(0, Math.min(duration, time)));
  };

  return (
    <div className="timeline-ruler-wrapper" style={{ width: totalWidth, position: 'relative' }}
      onClick={handleClick}
      onKeyDown={onKeyDown}
    >
      <div 
        className="timeline-ruler"
        role="slider"
        aria-label="Timeline ruler"
        aria-valuemin={0}
        aria-valuemax={duration}
        aria-valuenow={playheadPosition}
        tabIndex={0}
      />
      <div className="ruler-visuals" aria-hidden="true" style={{ position: 'absolute', top: 0, left: 0, width: '100%', height: '100%', pointerEvents: 'none' }}>
        {rulerMarks}
        
        {/* Playhead triangle on ruler */}
        <div 
          className="playhead-ruler-marker"
          style={{ left: playheadPosition * pixelsPerSecond }}
        >
          <div className="playhead-ruler-triangle" />
        </div>
      </div>
    </div>
  );
}

function getMajorInterval(duration: number, zoom: number): number {
  const targetPixels = 100;
  const interval = targetPixels / (zoom * PIXELS_PER_SECOND_BASE);
  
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