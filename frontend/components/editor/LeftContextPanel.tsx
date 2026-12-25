// LeftContextPanel - Transcript, Candidate, Assets tabs

'use client';

import React, { useEffect, useMemo, useState } from 'react';
import { useDraftContext } from './DraftProvider';
import { FileTextIcon, VideoIcon, FolderIcon, SearchIcon, PlayIcon, CopyIcon, MusicIcon, ImageIcon } from 'lucide-react';
import { api } from '@/lib/api';
import { useTranscriptSync } from '@/hooks/useTranscriptSync';

type ContextTab = 'transcript' | 'candidates' | 'assets';

interface TranscriptSegment {
  id: string;
  start: number;
  end: number;
  text: string;
  speaker?: string;
  confidence?: number;
}

interface ClipCandidate {
  id: string;
  title: string;
  startTime: number;
  endTime: number;
  score: number | null;
  reason: string;
  tags: string[];
  thumbnailUrl?: string;
}

interface AssetItem {
  id: string;
  name: string;
  type: 'video' | 'audio' | 'image' | 'caption';
  url: string;
  duration?: number;
  thumbnailUrl?: string;
}

export function LeftContextPanel() {
  const { draft, editorState, setPlayheadPosition, tracks, addClip } = useDraftContext();
  const [activeTab, setActiveTab] = useState<ContextTab>('transcript');
  const [searchQuery, setSearchQuery] = useState('');
  const [transcriptSegments, setTranscriptSegments] = useState<TranscriptSegment[]>([]);
  const [candidates, setCandidates] = useState<ClipCandidate[]>([]);
  const [assets, setAssets] = useState<AssetItem[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const draftRecord = draft as (typeof draft & {
    sourceVideoId?: string;
    source_video_id?: string;
    source_asset_id?: string;
    metadata?: { source_video_name?: string; media_asset_id?: string; source_asset_id?: string };
  }) | null;
  const sourceId = draftRecord?.sourceVideoId ?? draftRecord?.source_video_id ?? null;
  const mediaAssetId =
    draftRecord?.metadata?.media_asset_id
    ?? draftRecord?.metadata?.source_asset_id
    ?? draftRecord?.source_asset_id
    ?? null;
  const sourceName = draftRecord?.metadata?.source_video_name ?? 'Source video';

  useEffect(() => {
    let cancelled = false;
    setError(null);
    setTranscriptSegments([]);
    setCandidates([]);
    setAssets([]);

    const loadContext = async () => {
      setIsLoading(true);
      try {
        if (mediaAssetId) {
          const transcriptLists = await api.get<Array<{ id: string }>>(
            `/api/v1/media-assets/${mediaAssetId}/transcripts`,
          );
          if (!cancelled && transcriptLists.length > 0) {
            const transcript = await api.get<{
              segments?: Array<{
                id: string;
                start_ms: number;
                end_ms: number;
                text: string;
                speaker?: string;
                confidence?: number;
              }>;
            }>(`/api/v1/media-assets/${mediaAssetId}/transcripts/${transcriptLists[0].id}`);
            if (!cancelled) {
              setTranscriptSegments((transcript.segments ?? []).map(segment => ({
                id: segment.id,
                start: segment.start_ms / 1000,
                end: segment.end_ms / 1000,
                text: segment.text,
                speaker: segment.speaker,
                confidence: segment.confidence,
              })));
            }
          }

          let scenePage = 1;
          let sceneTotal = 0;
          let sceneRows: Array<{ scene_id: string; keyframe_asset_id?: string; start_ms: number; end_ms: number; keyframe_url?: string }> = [];
          do {
            const scenes = await api.get<{ scenes?: typeof sceneRows; total?: number; page?: number; page_size?: number }>(
              `/api/v1/sources/${mediaAssetId}/scenes?page=${scenePage}&page_size=100`,
            );
            sceneRows = [...sceneRows, ...(scenes.scenes ?? [])];
            sceneTotal = scenes.total ?? sceneRows.length;
            scenePage += 1;
            if ((scenes.page_size ?? 100) === 0) break;
          } while ((scenePage - 1) * 100 < sceneTotal);
          if (!cancelled) {
            setAssets([
              {
                id: mediaAssetId,
                name: sourceName,
                type: 'video',
                url: `/api/v1/media-assets/${mediaAssetId}/download`,
                duration: draftRecord?.duration,
              },
              ...sceneRows
              .filter(scene => scene.keyframe_url)
              .map(scene => ({
                id: scene.keyframe_asset_id ?? scene.scene_id,
                name: `Keyframe ${Math.round(scene.start_ms / 1000)}s`,
                type: 'image',
                url: scene.keyframe_url ?? '',
                duration: (scene.end_ms - scene.start_ms) / 1000,
                thumbnailUrl: scene.keyframe_url,
              })),
            ]);
          }
        }

        if (sourceId) {
          let candidateRows: Array<{
            candidate_id: string;
            start_source_ms: number;
            end_source_ms: number;
            rationale?: string;
            category?: string;
            score_breakdown?: { standalone?: number };
          }> = [];
          let cursor: string | undefined;
          const seenCursors = new Set<string>();
          do {
            const candidateResult = await api.get<{ items?: typeof candidateRows; total?: number; next_cursor?: string }>(
              `/api/v1/sources/${sourceId}/candidates?limit=100${cursor ? `&cursor=${encodeURIComponent(cursor)}` : ''}`,
            );
            candidateRows = [...candidateRows, ...(candidateResult.items ?? [])];
            cursor = candidateResult.next_cursor ?? undefined;
            if (cursor && seenCursors.has(cursor)) cursor = undefined;
            if (cursor) seenCursors.add(cursor);
          } while (cursor);
          if (!cancelled) {
            setCandidates(candidateRows.map(candidate => {
              const score = candidate.score_breakdown?.standalone ?? null;
              return {
                id: candidate.candidate_id,
                title: candidate.rationale?.slice(0, 80) || `Candidate ${candidate.category ?? ''}`.trim(),
                startTime: candidate.start_source_ms / 1000,
                endTime: candidate.end_source_ms / 1000,
                score,
                reason: candidate.rationale ?? 'No rationale provided',
                tags: candidate.category ? [candidate.category] : [],
              };
            }));
          }
        }
      } catch (loadError) {
        if (!cancelled) setError(loadError instanceof Error ? loadError.message : 'Unable to load context');
      } finally {
        if (!cancelled) setIsLoading(false);
      }
    };

    if (draft) loadContext();
    else setIsLoading(false);
    return () => { cancelled = true; };
  }, [draft?.id, mediaAssetId, sourceId]);

  const handleSegmentClick = (segment: TranscriptSegment) => {
    transcriptSync.seekToSegment(segment);
  };

  const handleCandidateAdd = (candidate: ClipCandidate) => {
    const targetTrack = tracks.find(track => track.type === 'video') ?? tracks[0];
    if (!targetTrack) return;
    addClip(targetTrack.id, {
      source_asset_id: mediaAssetId ?? sourceId ?? '',
      name: candidate.title,
      start_time: candidate.startTime,
      end_time: candidate.endTime,
      source_start_time: candidate.startTime,
      source_end_time: candidate.endTime,
      media_type: 'broll',
      volume: 1,
      opacity: 1,
      transform: {
        position: { x: 0, y: 0 },
        scale: { x: 1, y: 1 },
        rotation: 0,
        anchor_point: { x: 0.5, y: 0.5 },
        opacity: 1,
      },
      effects: [],
      crop: { top: 0, right: 0, bottom: 0, left: 0 },
      locked: false,
    });
  };

  const handleAssetAdd = (asset: AssetItem) => {
    const targetTrack = tracks.find(track =>
      asset.type === 'image' ? track.type === 'broll' : track.type === 'video',
    ) ?? tracks[0];
    if (!targetTrack) return;
    addClip(targetTrack.id, {
      source_asset_id: asset.id,
      name: asset.name,
      start_time: editorState.playheadPosition,
      end_time: editorState.playheadPosition + (asset.duration ?? 5),
      source_start_time: 0,
      source_end_time: asset.duration ?? 5,
      media_type: asset.type === 'image' ? 'broll' : asset.type === 'audio' ? 'audio' : asset.type === 'caption' ? 'caption' : 'video',
      volume: 1,
      opacity: 1,
      transform: {
        position: { x: 0, y: 0 },
        scale: { x: 1, y: 1 },
        rotation: 0,
        anchor_point: { x: 0.5, y: 0.5 },
        opacity: 1,
      },
      effects: [],
      crop: { top: 0, right: 0, bottom: 0, left: 0 },
      locked: false,
    });
  };

  const transcriptSync = useTranscriptSync(
    transcriptSegments,
    editorState.playheadPosition,
    setPlayheadPosition,
  );

  const normalizedSearch = searchQuery.trim().toLowerCase();
  const filteredTranscript = transcriptSync.filteredSegments;
  const filteredCandidates = candidates.filter(candidate =>
    candidate.title.toLowerCase().includes(normalizedSearch)
    || candidate.reason.toLowerCase().includes(normalizedSearch)
    || candidate.tags.some(tag => tag.toLowerCase().includes(normalizedSearch)),
  );
  const filteredAssets = assets.filter(asset =>
    asset.name.toLowerCase().includes(normalizedSearch),
  );

  return (
    <div className="left-context-panel" role="region" aria-label="Context panel">
      {/* Tab Bar */}
      <div
        className="context-tabs"
        role="tablist"
        aria-label="Context panels"
        onKeyDown={event => {
          if (!['ArrowLeft', 'ArrowRight', 'Home', 'End'].includes(event.key)) return;
          event.preventDefault();
          const tabs: ContextTab[] = ['transcript', 'candidates', 'assets'];
          const current = tabs.indexOf(activeTab);
          const next = event.key === 'Home'
            ? 0
            : event.key === 'End'
              ? tabs.length - 1
              : event.key === 'ArrowRight'
                ? (current + 1) % tabs.length
                : (current - 1 + tabs.length) % tabs.length;
          setActiveTab(tabs[next]);
          document.getElementById(`${tabs[next]}-tab`)?.focus();
        }}
      >
        <button
          role="tab"
          tabIndex={activeTab === 'transcript' ? 0 : -1}
          aria-selected={activeTab === 'transcript'}
          aria-controls="transcript-panel"
          id="transcript-tab"
          className={`context-tab ${activeTab === 'transcript' ? 'active' : ''}`}
          onClick={() => setActiveTab('transcript')}
        >
          <FileTextIcon size={16} aria-hidden="true" />
          <span>Transcript</span>
        </button>
        <button
          role="tab"
          tabIndex={activeTab === 'candidates' ? 0 : -1}
          aria-selected={activeTab === 'candidates'}
          aria-controls="candidates-panel"
          id="candidates-tab"
          className={`context-tab ${activeTab === 'candidates' ? 'active' : ''}`}
          onClick={() => setActiveTab('candidates')}
        >
          <VideoIcon size={16} aria-hidden="true" />
          <span>Candidates</span>
          <span className="tab-badge">{candidates.length}</span>
        </button>
        <button
          role="tab"
          tabIndex={activeTab === 'assets' ? 0 : -1}
          aria-selected={activeTab === 'assets'}
          aria-controls="assets-panel"
          id="assets-tab"
          className={`context-tab ${activeTab === 'assets' ? 'active' : ''}`}
          onClick={() => setActiveTab('assets')}
        >
          <FolderIcon size={16} aria-hidden="true" />
          <span>Assets</span>
        </button>
      </div>

      {/* Search */}
      <div className="context-search">
        <SearchIcon size={16} className="search-icon" aria-hidden="true" />
        <input
          type="search"
          placeholder="Search..."
          value={searchQuery}
          onChange={(e) => {
            setSearchQuery(e.target.value);
            if (activeTab === 'transcript') transcriptSync.setQuery(e.target.value);
          }}
          className="search-input"
          aria-label={`Search ${activeTab}`}
        />
      </div>

      {/* Panel Content */}
      <div className="context-content" role="tabpanel">
        {isLoading && (
          <div className="empty-state" role="status" aria-live="polite">
            <p>Loading context…</p>
          </div>
        )}
        {error && (
          <div className="empty-state" role="alert">
            <p>Unable to load context</p>
            <p>{error}</p>
          </div>
        )}
        {activeTab === 'transcript' && (
          <div id="transcript-panel" role="tabpanel" aria-labelledby="transcript-tab" className="transcript-panel">
            {filteredTranscript.length === 0 ? (
              <div className="empty-state">
                <FileTextIcon size={32} />
                <p>{searchQuery.trim()
                  ? 'No transcript segments match your search'
                  : 'No transcript segments available'}</p>
              </div>
            ) : (
              <ul className="transcript-list" role="list">
                {filteredTranscript.map(segment => (
                  <li 
                    key={segment.id} 
                    ref={node => transcriptSync.setActiveRef(segment.id, node)}
                    className={`transcript-segment ${transcriptSync.activeSegmentId === segment.id ? 'active' : ''}`}
                    onClick={() => handleSegmentClick(segment)}
                    role="button"
                    tabIndex={0}
                    onKeyDown={(e) => {
                      if (e.key === 'Enter' || e.key === ' ') {
                        e.preventDefault();
                        handleSegmentClick(segment);
                      }
                    }}
                    aria-label={`Segment at ${formatTime(segment.start)}: ${segment.text}`}
                  >
                    <div className="segment-header">
                      <span className="segment-time">{formatTime(segment.start)} - {formatTime(segment.end)}</span>
                      {segment.speaker && <span className="segment-speaker">{segment.speaker}</span>}
                      {segment.confidence !== undefined && (
                        <span className="segment-confidence" title={`Confidence: ${Math.round(segment.confidence * 100)}%`}>
                          {Math.round(segment.confidence * 100)}%
                        </span>
                      )}
                    </div>
                    <div className="segment-text">
                      {renderHighlightedText(segment.text, searchQuery)}
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </div>
        )}

        {activeTab === 'candidates' && (
          <div id="candidates-panel" role="tabpanel" aria-labelledby="candidates-tab" className="candidates-panel">
            {filteredCandidates.length === 0 ? (
              <div className="empty-state">
                <VideoIcon size={32} />
                <p>No clip candidates found</p>
                <button className="generate-button" disabled title="Candidate generation requires a completed analysis job">
                  Generate Candidates
                </button>
              </div>
            ) : (
              <div className="candidates-grid" role="list">
                {filteredCandidates.map(candidate => (
                  <article key={candidate.id} className="candidate-card" role="listitem">
                    <div className="candidate-thumbnail">
                      {candidate.thumbnailUrl ? (
                        <img src={candidate.thumbnailUrl} alt="" loading="lazy" />
                      ) : (
                        <VideoIcon size={24} className="thumb-placeholder" />
                      )}
                      <span className="candidate-duration">{formatTime(candidate.endTime - candidate.startTime)}</span>
                      <span className="candidate-score">
                        {candidate.score === null ? 'Score unavailable' : `${Math.round(candidate.score * 100)}%`}
                      </span>
                    </div>
                    <div className="candidate-info">
                      <h4 className="candidate-title">{candidate.title}</h4>
                      <p className="candidate-reason">{candidate.reason}</p>
                      <div className="candidate-tags">
                        {candidate.tags.map(tag => (
                          <span key={tag} className="tag">{tag}</span>
                        ))}
                      </div>
                      <div className="candidate-actions">
                        <button 
                          className="candidate-action primary"
                          onClick={() => handleCandidateAdd(candidate)}
                          aria-label={`Add "${candidate.title}" to timeline`}
                        >
                          <PlayIcon size={14} aria-hidden="true" />
                          Add to Timeline
                        </button>
                        <button 
                          className="candidate-action secondary"
                          onClick={() => setPlayheadPosition(candidate.startTime)}
                          aria-label={`Preview "${candidate.title}"`}
                        >
                          Preview
                        </button>
                      </div>
                    </div>
                  </article>
                ))}
              </div>
            )}
          </div>
        )}

        {activeTab === 'assets' && (
          <div id="assets-panel" role="tabpanel" aria-labelledby="assets-tab" className="assets-panel">
            {filteredAssets.length === 0 ? (
              <div className="empty-state">
                <FolderIcon size={32} />
                <p>No assets found</p>
              </div>
            ) : (
              <div className="assets-grid" role="list">
                {filteredAssets.map(asset => (
                  <article key={asset.id} className="asset-card" role="listitem">
                    <div className="asset-thumbnail">
                      {asset.thumbnailUrl ? (
                        <img src={asset.thumbnailUrl} alt="" loading="lazy" />
                      ) : (
                        <AssetTypeIcon type={asset.type} size={24} className="thumb-placeholder" />
                      )}
                      {asset.duration && (
                        <span className="asset-duration">{formatTime(asset.duration)}</span>
                      )}
                    </div>
                    <div className="asset-info">
                      <h4 className="asset-name" title={asset.name}>{asset.name}</h4>
                      <span className="asset-type">{asset.type}</span>
                    </div>
                    <button
                      className="asset-add-button"
                      onClick={() => handleAssetAdd(asset)}
                      aria-label={`Add ${asset.name} to timeline`}
                    >
                      <CopyIcon size={14} aria-hidden="true" />
                    </button>
                  </article>
                ))}
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}

function AssetTypeIcon({ type, size, className }: { type: AssetItem['type']; size: number; className?: string }) {
  switch (type) {
    case 'video': return <VideoIcon size={size} className={className} />;
    case 'audio': return <MusicIcon size={size} className={className} />;
    case 'image': return <ImageIcon size={size} className={className} />;
    case 'caption': return <FileTextIcon size={size} className={className} />;
  }
}

function formatTime(seconds: number): string {
  const mins = Math.floor(seconds / 60);
  const secs = Math.floor(seconds % 60);
  const ms = Math.floor((seconds % 1) * 100);
  return `${mins}:${secs.toString().padStart(2, '0')}.${ms.toString().padStart(2, '0')}`;
}

function renderHighlightedText(text: string, query: string): React.ReactNode {
  const normalized = query.trim();
  if (!normalized) return text;
  const escaped = normalized.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  const parts = text.split(new RegExp(`(${escaped})`, 'gi'));
  return parts.map((part, index) =>
    part.toLowerCase() === normalized.toLowerCase()
      ? <mark key={`${part}-${index}`}>{part}</mark>
      : part,
  );
}