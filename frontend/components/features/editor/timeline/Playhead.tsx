'use client';

import React from 'react';

export interface PlayheadProps {
  currentTime: number;
  duration: number;
  pixelsPerSecond: number;
  onSeek?: (time: number) => void;
  onDragStart?: () => void;
  onDragEnd?: () => void;
}

export function Playhead({
  currentTime,
  duration,
  pixelsPerSecond,
  onSeek,
  onDragStart,
  onDragEnd,
}: PlayheadProps) {
  const leftPercent = (currentTime / duration) * 100;

  const handleMouseDown = (e: React.MouseEvent) => {
    e.preventDefault();
    onDragStart?.();

    const handleMouseMove = (moveEvent: MouseEvent) => {
      const rect = (e.currentTarget as HTMLElement).parentElement?.getBoundingClientRect();
      if (rect) {
        const x = moveEvent.clientX - rect.left;
        const time = Math.max(0, Math.min(duration, (x / rect.width) * duration));
        onSeek?.(time);
      }
    };

    const handleMouseUp = () => {
      window.removeEventListener('mousemove', handleMouseMove);
      window.removeEventListener('mouseup', handleMouseUp);
      onDragEnd?.();
    };

    window.addEventListener('mousemove', handleMouseMove);
    window.addEventListener('mouseup', handleMouseUp);
  };

  return (
    <div
      className="pointer-events-none absolute bottom-0 top-0 w-px bg-red-500"
      style={{ left: `${leftPercent}%` }}
    >
      <div
        className="absolute -left-2 top-0 h-4 w-4 cursor-ew-resize rounded-full border-2 border-white bg-red-500 shadow-lg"
        onMouseDown={handleMouseDown}
        aria-label="Playhead"
        role="slider"
        aria-valuemin={0}
        aria-valuemax={duration}
        aria-valuenow={currentTime}
      />
      <div className="absolute -left-2 bottom-0 h-4 w-4 rounded-full border-2 border-white bg-red-500 shadow-lg" />
      <div className="absolute left-1/2 top-4 h-8 w-px -translate-x-1/2 bg-red-500" />
    </div>
  );
}
