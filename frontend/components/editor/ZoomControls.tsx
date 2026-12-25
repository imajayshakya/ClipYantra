// ZoomControls - Zoom slider, fit button, keyboard +/-

'use client';

import React from 'react';
import { MinusIcon, PlusIcon, MaximizeIcon, MinimizeIcon } from 'lucide-react';

interface ZoomControlsProps {
  zoomLevel: number;
  duration: number;
  onZoomChange: (zoom: number) => void;
  onFitToWidth: (containerWidth: number) => void;
  containerWidth?: number;
  onKeyDown?: (e: React.KeyboardEvent<HTMLDivElement>) => void;
}

const MIN_ZOOM = 0.1;
const MAX_ZOOM = 10;

export function ZoomControls({ 
  zoomLevel, 
  duration, 
  onZoomChange, 
  onFitToWidth,
  containerWidth = 1200,
  onKeyDown
}: ZoomControlsProps) {
  const handleZoomIn = () => {
    const newZoom = Math.min(MAX_ZOOM, zoomLevel * 1.5);
    onZoomChange(newZoom);
  };

  const handleZoomOut = () => {
    const newZoom = Math.max(MIN_ZOOM, zoomLevel / 1.5);
    onZoomChange(newZoom);
  };

  const handleZoomReset = () => {
    onZoomChange(1);
  };

  const handleFit = () => {
    onFitToWidth(containerWidth);
  };

  const handleSliderChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const newZoom = Math.max(MIN_ZOOM, Math.min(MAX_ZOOM, parseFloat(e.target.value)));
    onZoomChange(newZoom);
  };

  return (
    <div 
      className="zoom-controls" 
      role="group" 
      aria-label="Zoom controls"
      onKeyDown={onKeyDown || ((e) => {
        if (e.key === '=' || e.key === '+') { e.preventDefault(); handleZoomIn(); }
        else if (e.key === '-') { e.preventDefault(); handleZoomOut(); }
        else if (e.key === '\\') { e.preventDefault(); handleZoomReset(); }
        else if (e.key === '0') { e.preventDefault(); handleFit(); }
      })}
    >
      <button 
        className="zoom-button" 
        onClick={handleZoomOut} 
        aria-label="Zoom Out"
        title="Zoom Out (-)"
      >
        <MinusIcon size={16} />
      </button>
      
      <div className="zoom-slider-container">
        <input
          type="range"
          min={MIN_ZOOM}
          max={MAX_ZOOM}
          step={0.1}
          value={zoomLevel}
          onChange={handleSliderChange}
          className="zoom-slider"
          aria-label="Zoom level"
          aria-valuemin={MIN_ZOOM}
          aria-valuemax={MAX_ZOOM}
          aria-valuenow={zoomLevel}
        />
      </div>
      
      <button 
        className="zoom-button" 
        onClick={handleZoomIn} 
        aria-label="Zoom In"
        title="Zoom In (=)"
      >
        <PlusIcon size={16} />
      </button>
      
      <button 
        className="zoom-button zoom-reset" 
        onClick={handleZoomReset} 
        aria-label="Reset Zoom"
        title="Reset Zoom (\\\)"
      >
        <span className="zoom-value">{Math.round(zoomLevel * 100)}%</span>
      </button>
      
      <button 
        className="zoom-button zoom-fit" 
        onClick={handleFit} 
        aria-label="Fit to Width"
        title="Fit to Width (0)"
      >
        <MaximizeIcon size={16} />
      </button>
    </div>
  );
}

// Hook to calculate fit-to-width zoom
export function calculateFitZoom(duration: number, containerWidth: number): number {
  const PIXELS_PER_SECOND_BASE = 100;
  const totalWidth = duration * PIXELS_PER_SECOND_BASE;
  return Math.max(0.1, Math.min(10, containerWidth / totalWidth));
}