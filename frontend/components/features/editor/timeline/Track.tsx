'use client';

import React from 'react';
import { Card, CardContent } from '@/components/ui/card';

export interface TrackProps {
  trackId: string;
  trackType: 'video' | 'audio' | 'text' | 'effect';
  name: string;
  height?: number;
  isLocked?: boolean;
  isVisible?: boolean;
  isMuted?: boolean;
  onSelect?: (trackId: string) => void;
  onLockToggle?: (trackId: string) => void;
  onVisibilityToggle?: (trackId: string) => void;
  onMuteToggle?: (trackId: string) => void;
}

export function Track({
  trackId,
  trackType,
  name,
  height = 80,
  isLocked = false,
  isVisible = true,
  isMuted = false,
  onSelect,
  onLockToggle,
  onVisibilityToggle,
  onMuteToggle,
}: TrackProps) {
  const trackColors = {
    video: 'bg-blue-500',
    audio: 'bg-green-500',
    text: 'bg-purple-500',
    effect: 'bg-orange-500',
  };

  return (
    <div className="border-b border-border" style={{ height }} onClick={() => onSelect?.(trackId)}>
      <div className="flex h-full items-center gap-2 px-3">
        <div className={`h-3 w-3 rounded ${trackColors[trackType]}`} title={trackType} />
        <span className="flex-1 truncate text-sm font-medium">{name}</span>
        <div className="flex items-center gap-1">
          <button
            onClick={(e) => {
              e.stopPropagation();
              onLockToggle?.(trackId);
            }}
            className="hover:bg-accent rounded p-1"
            aria-label={isLocked ? 'Unlock track' : 'Lock track'}
            title={isLocked ? 'Locked' : 'Unlocked'}
          >
            {isLocked ? '🔒' : '🔓'}
          </button>
          <button
            onClick={(e) => {
              e.stopPropagation();
              onVisibilityToggle?.(trackId);
            }}
            className="hover:bg-accent rounded p-1"
            aria-label={isVisible ? 'Hide track' : 'Show track'}
            title={isVisible ? 'Visible' : 'Hidden'}
          >
            {isVisible ? '👁' : '🙈'}
          </button>
          {trackType === 'audio' && (
            <button
              onClick={(e) => {
                e.stopPropagation();
                onMuteToggle?.(trackId);
              }}
              className="hover:bg-accent rounded p-1"
              aria-label={isMuted ? 'Unmute track' : 'Mute track'}
              title={isMuted ? 'Muted' : 'Unmuted'}
            >
              {isMuted ? '🔇' : '🔊'}
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
