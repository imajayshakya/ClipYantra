'use client';

import React from 'react';
import { Button } from '@/components/ui/button';
import { Volume2, VolumeX, Volume } from '@/components/ui/icons';

export interface VolumeControlProps {
  volume: number;
  isMuted: boolean;
  onVolumeChange: (volume: number) => void;
  onMuteToggle: () => void;
  className?: string;
}

export function VolumeControl({
  volume,
  isMuted,
  onVolumeChange,
  onMuteToggle,
  className,
}: VolumeControlProps) {
  const volumeIcon =
    isMuted || volume === 0 ? (
      <VolumeX className="h-4 w-4" />
    ) : volume < 0.5 ? (
      <Volume className="h-4 w-4" />
    ) : (
      <Volume2 className="h-4 w-4" />
    );

  return (
    <div className={`flex items-center gap-2 ${className || ''}`}>
      <Button
        variant="ghost"
        size="icon"
        onClick={onMuteToggle}
        aria-label={isMuted ? 'Unmute' : 'Mute'}
      >
        {volumeIcon}
      </Button>
      <input
        type="range"
        min="0"
        max="1"
        step="0.01"
        value={isMuted ? 0 : volume}
        onChange={(e) => onVolumeChange(parseFloat(e.target.value))}
        className="accent-primary h-2 w-24"
        aria-label="Volume"
        disabled={isMuted}
      />
    </div>
  );
}
