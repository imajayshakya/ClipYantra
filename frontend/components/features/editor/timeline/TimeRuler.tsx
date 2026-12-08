'use client';

import React from 'react';

export interface TimeRulerProps {
  duration: number;
  pixelsPerSecond: number;
  startTime?: number;
  endTime?: number;
  showMilliseconds?: boolean;
  className?: string;
}

export function TimeRuler({
  duration,
  pixelsPerSecond,
  startTime = 0,
  endTime,
  showMilliseconds = false,
  className,
}: TimeRulerProps) {
  const maxTime = endTime || duration;
  const totalWidth = duration * pixelsPerSecond;
  const majorTickInterval = 5; // seconds
  const minorTickInterval = 1; // seconds

  const majorTicks = Array.from(
    { length: Math.floor(maxTime / majorTickInterval) + 1 },
    (_, i) => i * majorTickInterval
  );

  const minorTicks = Array.from(
    { length: Math.floor(maxTime / minorTickInterval) + 1 },
    (_, i) => i * minorTickInterval
  ).filter((t) => t % majorTickInterval !== 0);

  const formatTime = (seconds: number) => {
    const mins = Math.floor(seconds / 60);
    const secs = Math.floor(seconds % 60);
    const ms = Math.floor((seconds % 1) * 1000);
    if (showMilliseconds) {
      return `${mins}:${secs.toString().padStart(2, '0')}.${ms.toString().padStart(3, '0')}`;
    }
    return `${mins}:${secs.toString().padStart(2, '0')}`;
  };

  return (
    <div className={`h-8 border-b border-border ${className || ''}`} style={{ width: totalWidth }}>
      {majorTicks.map((tick) => (
        <div
          key={tick}
          className="absolute bottom-0 top-0 w-px bg-border"
          style={{ left: `${((tick * pixelsPerSecond) / totalWidth) * 100}%` }}
        >
          <span className="text-muted-foreground absolute bottom-full left-0 mb-1 -translate-x-1/2 whitespace-nowrap text-xs">
            {formatTime(tick)}
          </span>
        </div>
      ))}
      {minorTicks.map((tick) => (
        <div
          key={tick}
          className="bg-border/50 absolute bottom-0 top-1/2 w-px"
          style={{ left: `${((tick * pixelsPerSecond) / totalWidth) * 100}%` }}
        />
      ))}
    </div>
  );
}
