'use client';

import React from 'react';
import { Button } from '@/components/ui/button';
import {
  Play,
  Pause,
  SkipBack,
  SkipForward,
  Volume2,
  VolumeX,
  Maximize,
  Minimize,
} from '@/components/ui/icons';

export interface PreviewControlsProps {
  isPlaying: boolean;
  onPlay: () => void;
  onPause: () => void;
  onSeekBackward: () => void;
  onSeekForward: () => void;
  onVolumeToggle: () => void;
  isMuted: boolean;
  onFullscreen: () => void;
  isFullscreen: boolean;
  className?: string;
}

export function PreviewControls({
  isPlaying,
  onPlay,
  onPause,
  onSeekBackward,
  onSeekForward,
  onVolumeToggle,
  isMuted,
  onFullscreen,
  isFullscreen,
  className,
}: PreviewControlsProps) {
  return (
    <div className={`flex items-center gap-2 px-4 py-2 ${className || ''}`}>
      <Button variant="ghost" size="icon" onClick={onSeekBackward} aria-label="Seek backward 10s">
        <SkipBack className="h-5 w-5" />
      </Button>
      <Button
        variant="ghost"
        size="icon"
        onClick={isPlaying ? onPause : onPlay}
        aria-label={isPlaying ? 'Pause' : 'Play'}
      >
        {isPlaying ? <Pause className="h-5 w-5" /> : <Play className="h-5 w-5" />}
      </Button>
      <Button variant="ghost" size="icon" onClick={onSeekForward} aria-label="Seek forward 10s">
        <SkipForward className="h-5 w-5" />
      </Button>
      <div className="mx-2 h-8 w-px bg-border" />
      <Button
        variant="ghost"
        size="icon"
        onClick={onVolumeToggle}
        aria-label={isMuted ? 'Unmute' : 'Mute'}
      >
        {isMuted ? <VolumeX className="h-5 w-5" /> : <Volume2 className="h-5 w-5" />}
      </Button>
      <div className="mx-2 h-8 w-px bg-border" />
      <Button
        variant="ghost"
        size="icon"
        onClick={onFullscreen}
        aria-label={isFullscreen ? 'Exit fullscreen' : 'Enter fullscreen'}
      >
        {isFullscreen ? <Minimize className="h-5 w-5" /> : <Maximize className="h-5 w-5" />}
      </Button>
    </div>
  );
}
