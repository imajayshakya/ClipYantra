'use client';

import * as React from 'react';
import { cn } from '@/lib/utils';

interface TimelineProps {
  className?: string;
  duration: number;
  playheadPosition: number;
  onPlayheadChange: (position: number) => void;
  tracks: any[];
  onTrackChange: (trackId: string, changes: any) => void;
  zoom: number;
  onZoomChange: (zoom: number) => void;
}

export function Timeline({
  className,
  duration,
  playheadPosition,
  onPlayheadChange,
  tracks,
  onTrackChange,
  zoom,
  onZoomChange,
}: TimelineProps) {
  return (
    <div
      className={cn('relative flex-1 overflow-auto bg-surface-900', className)}
      role="region"
      aria-label="Video timeline"
      tabIndex={0}
    >
      <div className="flex min-w-max">
        {/* Time ruler */}
        <div className="w-12 flex-shrink-0 border-r border-surface-700">
          <div className="flex h-20 items-center justify-center border-b border-surface-700 bg-surface-800">
            <span className="font-mono text-xs text-surface-400">Time</span>
          </div>
          {tracks.map((track) => (
            <div
              key={track.id}
              className="flex h-40 items-center justify-center border-b border-surface-700"
            >
              <span className="text-xs text-surface-500">{track.name}</span>
            </div>
          ))}
        </div>

        {/* Timeline tracks */}
        <div className="relative flex-1">
          {/* Time markers */}
          <div className="pointer-events-none absolute left-0 right-0 top-0 h-20 border-b border-surface-700 bg-surface-800">
            {Array.from({ length: Math.ceil(duration / 10) }).map((_, i) => (
              <div
                key={i}
                className="absolute bottom-0 top-0 w-px bg-surface-600"
                style={{ left: `${((i * 10) / duration) * 100}%` }}
              />
            ))}
          </div>

          {/* Tracks */}
          <div className="relative">
            {tracks.map((track) => (
              <div key={track.id} className="relative h-40 border-b border-surface-700">
                {/* Track clips */}
                <div className="absolute inset-0 p-1">
                  {track.clips?.map((clip: any) => (
                    <div
                      key={clip.id}
                      className="absolute h-full cursor-pointer rounded border border-brand-400 bg-brand-500/80 transition-colors hover:bg-brand-500"
                      style={{
                        left: `${(clip.start / duration) * 100}%`,
                        width: `${((clip.end - clip.start) / duration) * 100}%`,
                      }}
                      role="button"
                      tabIndex={0}
                      aria-label={`${clip.name}: ${clip.start}s - ${clip.end}s`}
                    >
                      <span className="block truncate px-1 text-xs text-white">{clip.name}</span>
                    </div>
                  ))}
                </div>
              </div>
            ))}
          </div>

          {/* Playhead */}
          <div
            className="pointer-events-none absolute bottom-0 top-0 z-10 w-px bg-red-500"
            style={{ left: `${(playheadPosition / duration) * 100}%` }}
            aria-hidden="true"
          >
            <div className="absolute left-[-4px] top-0 h-2 w-2 -translate-x-1/2 -translate-y-1/2 rounded-full bg-red-500" />
            <div className="absolute bottom-0 left-[-4px] h-2 w-2 -translate-x-1/2 translate-y-1/2 rounded-full bg-red-500" />
          </div>
        </div>
      </div>
    </div>
  );
}
