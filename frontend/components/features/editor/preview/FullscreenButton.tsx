'use client';

import React from 'react';
import { Button } from '@/components/ui/button';
import { Maximize, Minimize } from '@/components/ui/icons';

export interface FullscreenButtonProps {
  isFullscreen: boolean;
  onToggle: () => void;
  className?: string;
}

export function FullscreenButton({ 
  isFullscreen, 
  onToggle,
  className 
}: FullscreenButtonProps) {
  return (
    <Button 
      variant="ghost" 
      size="icon" 
      onClick={onToggle} 
      aria-label={isFullscreen ? 'Exit fullscreen' : 'Enter fullscreen'}
      className={className}
    >
      {isFullscreen ? <Minimize className="h-5 w-5" /> : <Maximize className="h-5 w-5" />}
    </Button>
  );
}