// PreviewCanvas - Video preview with playback controls

'use client';

import React, { useRef, useEffect, useState, useCallback } from 'react';
import { useDraftContext } from './DraftProvider';
import { PlusIcon, RotateCcwIcon } from 'lucide-react';
import { 
  PlayIcon, 
  PauseIcon, 
  SkipBackIcon, 
  SkipForwardIcon,
  Volume2Icon,
  VolumeXIcon,
  MaximizeIcon,
  MinimizeIcon,
  SettingsIcon,
  ExpandIcon,
  CropIcon
} from 'lucide-react';

interface PreviewCanvasProps {
  className?: string;
}

export function PreviewCanvas({ className = '' }: PreviewCanvasProps) {
  const { 
    draft, 
    tracks, 
    clips, 
    editorState, 
    setPlayheadPosition, 
    setIsPlaying,
    isPlaying: contextIsPlaying,
  } = useDraftContext();

  const videoRef = useRef<HTMLVideoElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const containerRef = useRef<HTMLDivElement>(null);
  const [isPlaying, setIsPlayingLocal] = useState(false);
  const [currentTime, setCurrentTime] = useState(0);
  const [duration, setDuration] = useState(0);
  const [volume, setVolume] = useState(1);
  const [isMuted, setIsMuted] = useState(false);
  const [playbackRate, setPlaybackRate] = useState(1);
  const [isFullscreen, setIsFullscreen] = useState(false);
  const [showControls, setShowControls] = useState(true);
  const [controlsTimeout, setControlsTimeout] = useState<NodeJS.Timeout | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [aspectRatio, setAspectRatio] = useState<'16:9' | '9:16'>('16:9');
  const [showSafeArea, setShowSafeArea] = useState(true);
  const [inspectorPreview, setInspectorPreview] = useState<Record<string, unknown>>({});

  // Sync with editor state
  useEffect(() => {
    setIsPlayingLocal(contextIsPlaying);
  }, [contextIsPlaying]);

  useEffect(() => {
    setPlaybackRate(editorState.zoomLevel); // Use zoom level as proxy for playback rate for now
  }, [editorState.zoomLevel]);

  // Seek to playhead position when it changes
  useEffect(() => {
    if (videoRef.current && Math.abs(videoRef.current.currentTime - editorState.playheadPosition) > 0.5) {
      videoRef.current.currentTime = editorState.playheadPosition;
    }
  }, [editorState.playheadPosition]);

  useEffect(() => {
    setInspectorPreview({});
    const handleInspectorPreview = (event: Event) => {
      const detail = (event as CustomEvent<{ clipId: string; updates: Record<string, unknown> }>).detail;
      if (detail?.clipId && detail.clipId === editorState.selectedClipId) {
        setInspectorPreview(prev => ({ ...prev, ...detail.updates }));
      }
    };
    const handleInspectorCancel = () => setInspectorPreview({});

    window.addEventListener('clipyantra:inspector-preview', handleInspectorPreview);
    window.addEventListener('clipyantra:inspector-preview-cancel', handleInspectorCancel);
    return () => {
      window.removeEventListener('clipyantra:inspector-preview', handleInspectorPreview);
      window.removeEventListener('clipyantra:inspector-preview-cancel', handleInspectorCancel);
    };
  }, [editorState.selectedClipId]);

  // Auto-hide controls
  useEffect(() => {
    if (isPlaying && showControls) {
      const timeout = setTimeout(() => setShowControls(false), 3000);
      setControlsTimeout(timeout);
      return () => clearTimeout(timeout);
    }
  }, [isPlaying, showControls]);

  // Video event handlers
  const handleLoadedMetadata = () => {
    if (videoRef.current) {
      setDuration(videoRef.current.duration);
    }
  };

  const handleTimeUpdate = () => {
    if (videoRef.current) {
      const time = videoRef.current.currentTime;
      setCurrentTime(time);
      setPlayheadPosition(time);
    }
  };

  const handlePlay = () => {
    setIsPlayingLocal(true);
    setIsPlaying(true);
  };

  const handlePause = () => {
    setIsPlayingLocal(false);
    setIsPlaying(false);
  };

  const handleEnded = () => {
    setIsPlayingLocal(false);
    setIsPlaying(false);
    setPlayheadPosition(0);
    if (videoRef.current) {
      videoRef.current.currentTime = 0;
    }
  };

  const handleError = (e: React.SyntheticEvent<HTMLVideoElement>) => {
    const video = e.currentTarget;
    setError(`Video error: ${video.error?.message || 'Unknown error'}`);
    console.error('Video error:', video.error);
  };

  const handleCanPlay = () => {
    setError(null);
  };

  // Control handlers
  const togglePlayPause = () => {
    if (videoRef.current) {
      if (isPlaying) {
        videoRef.current.pause();
      } else {
        videoRef.current.play().catch(err => {
          console.error('Play failed:', err);
          setError('Playback failed. Click to retry.');
        });
      }
    }
  };

  const handleSeek = (time: number) => {
    if (videoRef.current) {
      videoRef.current.currentTime = Math.max(0, Math.min(duration, time));
      setPlayheadPosition(videoRef.current.currentTime);
    }
  };

  const handleVolumeChange = (value: number) => {
    if (videoRef.current) {
      videoRef.current.volume = value;
      setVolume(value);
      setIsMuted(value === 0);
    }
  };

  const toggleMute = () => {
    if (videoRef.current) {
      videoRef.current.muted = !isMuted;
      setIsMuted(!isMuted);
    }
  };

  const handlePlaybackRateChange = (rate: number) => {
    if (videoRef.current) {
      videoRef.current.playbackRate = rate;
      setPlaybackRate(rate);
    }
  };

  const toggleFullscreen = async () => {
    if (!containerRef.current) return;
    
    try {
      if (!isFullscreen) {
        await containerRef.current.requestFullscreen();
        setIsFullscreen(true);
      } else {
        await document.exitFullscreen();
        setIsFullscreen(false);
      }
    } catch (err) {
      console.error('Fullscreen error:', err);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
      // Don't handle shortcuts when typing in inputs
      const target = e.target as HTMLElement;
      if (target.tagName === 'INPUT' || target.tagName === 'TEXTAREA' || target.isContentEditable) {
        return;
      }
    
    switch (e.key) {
      case ' ':
      case 'k':
        e.preventDefault();
        togglePlayPause();
        break;
      case 'ArrowLeft':
        e.preventDefault();
        handleSeek(currentTime - 5);
        break;
      case 'ArrowRight':
        e.preventDefault();
        handleSeek(currentTime + 5);
        break;
      case 'ArrowUp':
        e.preventDefault();
        handleVolumeChange(Math.min(1, volume + 0.1));
        break;
      case 'ArrowDown':
        e.preventDefault();
        handleVolumeChange(Math.max(0, volume - 0.1));
        break;
      case 'm':
        toggleMute();
        break;
      case 'f':
        toggleFullscreen();
        break;
        case 'a':
        case 'A':
          e.preventDefault();
          toggleAspectRatio();
          break;
      case '0':
        handleSeek(0);
        break;
      case 'Home':
        handleSeek(0);
        break;
      case 'End':
        handleSeek(duration);
        break;
    }
  };

    const toggleAspectRatio = () => {
      setAspectRatio(prev => prev === '16:9' ? '9:16' : '16:9');
    };

  const handleMouseMove = () => {
    setShowControls(true);
    if (controlsTimeout) {
      clearTimeout(controlsTimeout);
    }
    const timeout = setTimeout(() => setShowControls(false), 3000);
    setControlsTimeout(timeout);
  };

  // Generate video source from timeline - in real implementation, this would 
  // fetch a rendered preview URL from the backend
  const getVideoSource = useCallback(() => {
    // For now, return a placeholder - in reality this would be a rendered preview
    // or the source video with time range
    if (draft?.sourceVideoId) {
      return `/api/v1/videos/${draft.sourceVideoId}/stream`;
    }
    return null;
  }, [draft]);

  const videoSrc = getVideoSource();

  const getInspectorCropStyle = (): React.CSSProperties => {
    if (typeof inspectorPreview.crop !== 'object' || inspectorPreview.crop === null) {
      return {};
    }
    const crop = inspectorPreview.crop as Record<string, unknown>;
    const width = typeof crop.width === 'number' ? crop.width : null;
    const height = typeof crop.height === 'number' ? crop.height : null;
    if (width !== null && height !== null) {
      const x = typeof crop.x === 'number' ? crop.x : 0;
      const y = typeof crop.y === 'number' ? crop.y : 0;
      return {
        left: `${Math.max(0, Math.min(100, (100 - width) / 2 + x))}%`,
        top: `${Math.max(0, Math.min(100, (100 - height) / 2 + y))}%`,
        width: `${Math.max(1, Math.min(100, width))}%`,
        height: `${Math.max(1, Math.min(100, height))}%`,
      };
    }
    return {
      inset: `${String(crop.top ?? 0)}% ${String(crop.right ?? 0)}% ${String(crop.bottom ?? 0)}% ${String(crop.left ?? 0)}%`,
    };
  };

  return (
    <div
      ref={containerRef}
        className={`preview-canvas ${className} ${isPlaying ? 'playing' : ''} ${isFullscreen ? 'fullscreen' : ''} ${showControls ? 'show-controls' : ''} ${error ? 'has-error' : ''} aspect-${aspectRatio.replace(':', '-')}`}
      onMouseMove={handleMouseMove}
      onMouseLeave={() => isPlaying && setShowControls(false)}
      onKeyDown={handleKeyDown}
      tabIndex={0}
      role="region"
      aria-label="Video preview"
    >
      {/* Video Element */}
      <div className="preview-video-container">
        {videoSrc ? (
          <video
            ref={videoRef}
            src={videoSrc}
            onLoadedMetadata={handleLoadedMetadata}
            onTimeUpdate={handleTimeUpdate}
            onPlay={handlePlay}
            onPause={handlePause}
            onEnded={handleEnded}
            onError={handleError}
            onCanPlay={handleCanPlay}
            playsInline
            crossOrigin="anonymous"
            style={{ 
              transform: `scaleX(${editorState.zoomLevel < 0 ? -1 : 1}) rotate(${0}deg)`,
            }}
          />
        ) : (
          <canvas 
            ref={canvasRef} 
            className="preview-placeholder"
            width={1280}
            height={720}
          />
        )}
        
          {/* Safe Area Overlay for 9:16 */}
          {aspectRatio === '9:16' && showSafeArea && (
            <div data-testid="safe-area-overlay" className="safe-area-overlay" aria-hidden="true">
              <div className="safe-area-inner" />
            </div>
          )}

          {typeof inspectorPreview.crop === 'object' && inspectorPreview.crop !== null && (
            <div
              data-testid="inspector-crop-overlay"
              className="inspector-crop-overlay"
              style={getInspectorCropStyle()}
              aria-hidden="true"
            />
          )}

          {typeof inspectorPreview.caption === 'object' && inspectorPreview.caption !== null && (
            <div
              data-testid="inspector-caption-preview"
              className="inspector-caption-preview"
              style={{
                left: `${String((inspectorPreview.caption as Record<string, unknown>).position ? ((inspectorPreview.caption as Record<string, unknown>).position as Record<string, unknown>).x : 50)}%`,
                top: `${String((inspectorPreview.caption as Record<string, unknown>).position ? ((inspectorPreview.caption as Record<string, unknown>).position as Record<string, unknown>).y : 80)}%`,
              }}
              aria-hidden="true"
            >
              {String((inspectorPreview.caption as Record<string, unknown>).text ?? '')}
            </div>
          )}

          {typeof inspectorPreview.brand === 'object' && inspectorPreview.brand !== null && (
            <div
              data-testid="inspector-brand-preview"
              className="inspector-brand-preview"
              aria-hidden="true"
            >
              {String((inspectorPreview.brand as Record<string, unknown>).watermarkText ?? '')}
            </div>
          )}
        
        {/* Playhead indicator overlay */}
        {duration > 0 && (
          <div 
            className="preview-playhead-overlay"
            style={{ left: `${(currentTime / duration) * 100}%` }}
          />
        )}
      </div>

      {/* Placeholder / Error State */}
      {!videoSrc && (
        <div className="preview-placeholder-content">
          <div className="placeholder-icon">
            <MaximizeIcon size={64} />
          </div>
          <h3>No Preview Available</h3>
          <p>Add a source video to the draft to enable preview</p>
          {draft && (
            <button className="placeholder-action" onClick={() => console.log('Open source picker')}>
              <PlusIcon size={24} />
              Select Source Video
            </button>
          )}
        </div>
      )}

      {error && (
        <div className="preview-error" role="alert">
          <SettingsIcon size={32} />
          <p>{error}</p>
          <button onClick={() => videoRef.current?.load()}>Retry</button>
        </div>
      )}

      {/* Controls Overlay */}
      <div className="preview-controls" role="toolbar" aria-label="Playback controls">
        {/* Top Bar - Info */}
        <div className="controls-top">
          <div className="preview-title">
            {draft ? draft.name : 'Untitled Preview'}
            {draft && <span className="preview-version">v{draft.version}</span>}
          </div>
          <div className="preview-timecode">
            {formatTimecode(currentTime)} / {formatTimecode(duration)}
          </div>
        </div>

        {/* Bottom Bar - Playback Controls */}
        <div className="controls-bottom">
          <div className="controls-left" style={{ display: 'flex', gap: '8px' }}>
            <button
              className="control-button"
              onClick={() => handleSeek(0)}
              aria-label="Restart"
              title="Restart (0)"
            >
              <SkipBackIcon size={24} />
            </button>
            <button
              className="control-button"
              onClick={() => handleSeek(Math.max(0, currentTime - 10))}
              aria-label="Rewind 10s"
              title="Rewind 10s (←)"
            >
              <SkipBackIcon size={24} />
            </button>
            <button
              className={`control-button play-pause ${isPlaying ? 'playing' : ''}`}
              onClick={togglePlayPause}
              aria-label={isPlaying ? 'Pause' : 'Play'}
              title={isPlaying ? 'Pause (Space)' : 'Play (Space)'}
            >
              {isPlaying ? <PauseIcon size={24} /> : <PlayIcon size={24} />}
            </button>
            <button
              className="control-button"
              onClick={() => handleSeek(Math.min(duration, currentTime + 10))}
              aria-label="Forward 10s"
              title="Forward 10s (→)"
            >
              <SkipForwardIcon size={24} />
            </button>
            <button
              className="control-button"
              onClick={() => handleSeek(duration)}
              aria-label="Go to End"
              title="Go to End (End)"
            >
              <SkipForwardIcon size={24} />
            </button>
          </div>

          <div className="controls-center">
            <div className="progress-bar" onClick={(e) => {
              const rect = e.currentTarget.getBoundingClientRect();
              const percent = (e.clientX - rect.left) / rect.width;
              handleSeek(percent * duration);
            }} role="slider" aria-label="Playback progress" aria-valuemin={0} aria-valuemax={duration} aria-valuenow={currentTime} tabIndex={0}>
              <div 
                className="progress-filled" 
                style={{ width: duration > 0 ? `${(currentTime / duration) * 100}%` : '0%' }}
              />
              <div 
                className="progress-handle"
                style={{ left: duration > 0 ? `${(currentTime / duration) * 100}%` : '0%' }}
              />
            </div>
          </div>

          <div className="controls-right">
            <div className="volume-control">
              <button
                className="control-button"
                onClick={toggleMute}
                aria-label={isMuted ? 'Unmute' : 'Mute'}
                title={isMuted ? 'Unmute (M)' : 'Mute (M)'}
              >
                {isMuted || volume === 0 ? <VolumeXIcon size={24} /> : <Volume2Icon size={24} />}
              </button>
              <input
                type="range"
                min={0}
                max={1}
                step={0.05}
                value={isMuted ? 0 : volume}
                onChange={(e) => handleVolumeChange(parseFloat(e.target.value))}
                className="volume-slider"
                aria-label="Volume"
              />
            </div>

            <div className="playback-rate">
              <select
                value={playbackRate}
                onChange={(e) => handlePlaybackRateChange(parseFloat(e.target.value))}
                className="rate-select"
                aria-label="Playback speed"
              >
                <option value={0.25}>0.25x</option>
                <option value={0.5}>0.5x</option>
                <option value={0.75}>0.75x</option>
                <option value={1}>1x</option>
                <option value={1.25}>1.25x</option>
                <option value={1.5}>1.5x</option>
                <option value={2}>2x</option>
              </select>
            </div>

                          <div className="aspect-controls">
                            <button
                              className="control-button"
                              onClick={toggleAspectRatio}
                              aria-label={`Switch to ${aspectRatio === '16:9' ? '9:16' : '16:9'} aspect ratio`}
                              title={`Aspect Ratio: ${aspectRatio} (A)`}
                            >
                              <CropIcon size={24} />
                              <span className="aspect-label">{aspectRatio}</span>
                            </button>

                            {aspectRatio === '9:16' && (
                              <label className="safe-area-toggle" title="Toggle Safe Area (90% center)">
                                <input
                                  type="checkbox"
                                  checked={showSafeArea}
                                  onChange={(e) => setShowSafeArea(e.target.checked)}
                                  aria-label="Show safe area overlay"
                                />
                                <span>Safe Area</span>
                              </label>
                            )}
                          </div>

            <button
              className="control-button"
              onClick={toggleFullscreen}
              aria-label={isFullscreen ? 'Exit Fullscreen' : 'Enter Fullscreen'}
              title={isFullscreen ? 'Exit Fullscreen (F)' : 'Fullscreen (F)'}
            >
              {isFullscreen ? <MinimizeIcon size={24} /> : <MaximizeIcon size={24} />}
            </button>
          </div>
        </div>
      </div>

      {/* Canvas overlay for rendering compositions */}
      <canvas
        ref={canvasRef}
        className="preview-composition-canvas"
        style={{ display: 'none' }}
      />
    </div>
  );
}

function formatTimecode(seconds: number): string {
  if (!isFinite(seconds) || seconds < 0) return '00:00:00';
  const hours = Math.floor(seconds / 3600);
  const mins = Math.floor((seconds % 3600) / 60);
  const secs = Math.floor(seconds % 60);
  return `${hours.toString().padStart(2, '0')}:${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
}