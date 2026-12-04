'use client';

import React from 'react';
import { Button } from '@/components/ui/button';
import { ZoomIn, ZoomOut, Minus, Plus } from '@/components/ui/icons';

export interface ZoomControlProps {
  zoom: number;
  minZoom: number;
  maxZoom: number;
  onZoomChange: (zoom: number) => void;
  onZoomIn: () => void;
  onZoomOut: () => void;
  onZoomReset: () => void;
  className?: string;
}

export function ZoomControl({ 
  zoom, 
  minZoom = 0.1, 
  maxZoom = 10, 
  onZoomChange, 
  onZoomIn, 
  onZoomOut, 
  onZoomReset,
  className 
}: ZoomControlProps) {
  return (
    <div className={`flex items-center gap-2 ${className || ''}`}>
      <Button 
        variant="outline" 
        size="icon" 
        onClick={onZoomOut} 
        disabled={zoom <= minZoom}
        aria-label="Zoom out"
      >
        <ZoomOut className="h-4 w-4" />
      </Button>
      <div className="w-32">
        <input
          type="range"
          min={minZoom}
          max={maxZoom}
          step={0.1}
          value={zoom}
          onChange={(e) => onZoomChange(parseFloat(e.target.value))}
          className="w-full h-2 accent-primary"
          aria-label="Zoom level"
        />
      </div>
      <Button 
        variant="outline" 
        size="icon" 
        onClick={onZoomIn} 
        disabled={zoom >= maxZoom}
        aria-label="Zoom in"
      >
        <ZoomIn className="h-4 w-4" />
      </Button>
      <Button 
        variant="ghost" 
        size="icon" 
        onClick={onZoomReset} 
        aria-label="Reset zoom"
      >
        <span className="text-xs font-mono">1x</span>
      </Button>
    </div>
  );
}