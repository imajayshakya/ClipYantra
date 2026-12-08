'use client';

import React from 'react';

export interface ClipProps {
  clipId: string;
  name: string;
  startTime: number;
  endTime: number;
  trackId: string;
  color?: string;
  isSelected?: boolean;
  onSelect?: (clipId: string) => void;
  onDragStart?: (clipId: string, event: React.DragEvent) => void;
  onDragEnd?: (clipId: string) => void;
  onResizeStart?: (clipId: string, edge: 'start' | 'end', event: React.MouseEvent) => void;
  onResizeEnd?: (clipId: string) => void;
}

export function Clip({
  clipId,
  name,
  startTime,
  endTime,
  trackId,
  color = '#3b82f6',
  isSelected = false,
  onSelect,
  onDragStart,
  onDragEnd,
  onResizeStart,
  onResizeEnd,
}: ClipProps) {
  const duration = endTime - startTime;
  const widthPercent = duration * 10; // 10% per second for visualization
  const leftPercent = startTime * 10;

  const handleMouseDown = (e: React.MouseEvent, edge: 'start' | 'end') => {
    e.stopPropagation();
    onResizeStart?.(clipId, edge, e);
  };

  return (
    <div
      className={`absolute top-0 h-full cursor-pointer rounded transition-all ${
        isSelected ? 'ring-primary ring-2 ring-offset-2' : ''
      }`}
      style={{
        left: `${leftPercent}%`,
        width: `${Math.max(widthPercent, 2)}%`,
        backgroundColor: color,
      }}
      onClick={(e) => {
        e.stopPropagation();
        onSelect?.(clipId);
      }}
      onDragStart={(e) => onDragStart?.(clipId, e)}
      onDragEnd={() => onDragEnd?.(clipId)}
      draggable
    >
      <div className="flex h-full items-center justify-between overflow-hidden px-2 text-xs text-white">
        <span className="truncate">{name}</span>
        <span>{duration.toFixed(1)}s</span>
      </div>
      <div
        className="absolute bottom-0 left-0 top-0 w-1 cursor-ew-resize bg-white/50 hover:bg-white"
        onMouseDown={(e) => handleMouseDown(e, 'start')}
        aria-label="Resize start"
      />
      <div
        className="absolute bottom-0 right-0 top-0 w-1 cursor-ew-resize bg-white/50 hover:bg-white"
        onMouseDown={(e) => handleMouseDown(e, 'end')}
        aria-label="Resize end"
      />
    </div>
  );
}
