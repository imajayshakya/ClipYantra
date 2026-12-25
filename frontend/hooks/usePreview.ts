// usePreview - Preview state management with HLS.js lifecycle, seek, playback rate

'use client';

import { useState, useCallback, useEffect, useRef } from 'react';

interface UsePreviewOptions {
  src: string | null;
  autoPlay?: boolean;
  onTimeUpdate?: (time: number) => void;
  onDurationChange?: (duration: number) => void;
  onError?: (error: Error) => void;
  onPlay?: () => void;
  onPause?: () => void;
  onEnded?: () => void;
}

interface UsePreviewReturn {
  videoRef: React.RefObject<HTMLVideoElement>;
  isPlaying: boolean;
  currentTime: number;
  duration: number;
  volume: number;
  isMuted: boolean;
  playbackRate: number;
  error: Error | null;
  play: () => Promise<void>;
  pause: () => void;
  seek: (time: number) => void;
  setVolume: (volume: number) => void;
  toggleMute: () => void;
  setPlaybackRate: (rate: number) => void;
  replay: () => void;
}

export function usePreview({
  src,
  autoPlay = false,
  onTimeUpdate,
  onDurationChange,
  onError,
  onPlay,
  onPause,
  onEnded,
}: UsePreviewOptions): UsePreviewReturn {
  const videoRef = useRef<HTMLVideoElement>(null);
  const [isPlaying, setIsPlaying] = useState(false);
  const [currentTime, setCurrentTime] = useState(0);
  const [duration, setDuration] = useState(0);
  const [volume, setVolumeState] = useState(1);
  const [isMuted, setIsMutedState] = useState(false);
  const [playbackRate, setPlaybackRateState] = useState(1);
  const [error, setError] = useState<Error | null>(null);
  const pendingSeekRef = useRef<number | null>(null);

  // Handle video events
  useEffect(() => {
    const video = videoRef.current;
    if (!video) return;

    const handleLoadedMetadata = () => {
      setDuration(video.duration);
      onDurationChange?.(video.duration);
      
      // Apply pending seek if any
      if (pendingSeekRef.current !== null) {
        video.currentTime = pendingSeekRef.current;
        pendingSeekRef.current = null;
      }
    };

    const handleTimeUpdate = () => {
      setCurrentTime(video.currentTime);
      onTimeUpdate?.(video.currentTime);
    };

    const handlePlay = () => {
      setIsPlaying(true);
      onPlay?.();
    };

    const handlePause = () => {
      setIsPlaying(false);
      onPause?.();
    };

    const handleEnded = () => {
      setIsPlaying(false);
      setCurrentTime(0);
      onEnded?.();
    };

    const handleError = () => {
      const err = video.error ? new Error(video.error.message || 'Video playback error') : new Error('Unknown video error');
      setError(err);
      onError?.(err);
    };

    const handleCanPlay = () => {
      setError(null);
    };

    video.addEventListener('loadedmetadata', handleLoadedMetadata);
    video.addEventListener('timeupdate', handleTimeUpdate);
    video.addEventListener('play', handlePlay);
    video.addEventListener('pause', handlePause);
    video.addEventListener('ended', handleEnded);
    video.addEventListener('error', handleError);
    video.addEventListener('canplay', handleCanPlay);

    return () => {
      video.removeEventListener('loadedmetadata', handleLoadedMetadata);
      video.removeEventListener('timeupdate', handleTimeUpdate);
      video.removeEventListener('play', handlePlay);
      video.removeEventListener('pause', handlePause);
      video.removeEventListener('ended', handleEnded);
      video.removeEventListener('error', handleError);
      video.removeEventListener('canplay', handleCanPlay);
    };
  }, [onTimeUpdate, onDurationChange, onError, onPlay, onPause, onEnded]);

  // Update video src when it changes
  useEffect(() => {
    const video = videoRef.current;
    if (!video) return;

    if (src) {
      video.src = src;
      video.load();
      if (autoPlay) {
        video.play().catch(() => {
          // Autoplay prevented - user interaction required
        });
      }
    } else {
      video.removeAttribute('src');
      video.load();
    }
  }, [src, autoPlay]);

  // Sync playback rate
  useEffect(() => {
    if (videoRef.current) {
      videoRef.current.playbackRate = playbackRate;
    }
  }, [playbackRate]);

  // Sync volume and mute
  useEffect(() => {
    if (videoRef.current) {
      videoRef.current.volume = isMuted ? 0 : volume;
      videoRef.current.muted = isMuted;
    }
  }, [volume, isMuted]);

  const play = useCallback(async () => {
    const video = videoRef.current;
    if (!video) return;
    
    try {
      await video.play();
    } catch (err) {
      setError(err as Error);
      throw err;
    }
  }, []);

  const pause = useCallback(() => {
    const video = videoRef.current;
    if (video) {
      video.pause();
    }
  }, []);

  const seek = useCallback((time: number) => {
    const video = videoRef.current;
    const clampedTime = Math.max(0, Math.min(duration || Infinity, time));
    
    if (video && video.readyState >= 1) {
      video.currentTime = clampedTime;
      setCurrentTime(clampedTime);
      onTimeUpdate?.(clampedTime);
    } else {
      // Queue seek for when metadata loads
      pendingSeekRef.current = clampedTime;
    }
  }, [duration, onTimeUpdate]);

  const setVolume = useCallback((value: number) => {
    const clamped = Math.max(0, Math.min(1, value));
    setVolumeState(clamped);
    if (clamped > 0) {
      setIsMutedState(false);
    }
  }, []);

  const toggleMute = useCallback(() => {
    setIsMutedState(prev => !prev);
  }, []);

  const setPlaybackRate = useCallback((rate: number) => {
    const clamped = Math.max(0.1, Math.min(4, rate));
    setPlaybackRateState(clamped);
  }, []);

  const replay = useCallback(() => {
    seek(0);
    play();
  }, [seek, play]);

  return {
    videoRef,
    isPlaying,
    currentTime,
    duration,
    volume,
    isMuted,
    playbackRate,
    error,
    play,
    pause,
    seek,
    setVolume,
    toggleMute,
    setPlaybackRate,
    replay,
  };
}

// Format timecode helper
export function formatTimecode(seconds: number): string {
  if (!isFinite(seconds) || seconds < 0) return '00:00:00';
  const hours = Math.floor(seconds / 3600);
  const mins = Math.floor((seconds % 3600) / 60);
  const secs = Math.floor(seconds % 60);
  const frames = Math.floor((seconds % 1) * 30); // 30fps
  return `${hours.toString().padStart(2, '0')}:${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}:${frames.toString().padStart(2, '0')}`;
}

// Safe area constants for 9:16 (90% center safe area)
export const SAFE_AREA_RATIOS = {
  '16:9': { horizontal: 0.9, vertical: 0.9 }, // 90% both axes
  '9:16': { horizontal: 0.9, vertical: 0.9 }, // 90% center
} as const;

export function getSafeAreaStyles(aspectRatio: '16:9' | '9:16', containerWidth: number, containerHeight: number) {
  const ratios = SAFE_AREA_RATIOS[aspectRatio];
  const safeWidth = containerWidth * ratios.horizontal;
  const safeHeight = containerHeight * ratios.vertical;
  const left = (containerWidth - safeWidth) / 2;
  const top = (containerHeight - safeHeight) / 2;
  
  return {
    width: safeWidth,
    height: safeHeight,
    left,
    top,
  };
}