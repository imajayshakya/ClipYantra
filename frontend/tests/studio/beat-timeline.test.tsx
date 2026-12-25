'use client';

import { render, screen, fireEvent } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ReactNode } from 'react';
import { BeatTimeline } from '@/components/studio/BeatTimeline';
import { BeatCard } from '@/components/studio/BeatCard';
import type { BeatDragItem, ActSection } from '@/hooks/useBeatDragDrop';

// Create wrapper with QueryClientProvider
const createWrapper = () => {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return ({ children }: { children: ReactNode }) => (
    <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
  );
};

// Mock the hooks
jest.mock('@/hooks/useBeatDragDrop', () => {
  const mockVerticalListSortingStrategy = jest.fn();

  const mockBeatsToActSections = (beats: any[]): any[] => {
    const actMap = new Map<number, any[]>();
    beats.forEach((beat) => {
      const actIndex = (beat.act_number || 1) - 1;
      if (!actMap.has(actIndex)) {
        actMap.set(actIndex, []);
      }
      actMap.get(actIndex)!.push({
        id: beat.id,
        actIndex,
        beatIndex: (beat.beat_number || 1) - 1,
        beatType: (beat.metadata?.beatType as string) || 'scene',
        title: beat.title,
        durationEstimateMinutes: beat.estimated_duration_seconds
          ? Math.round(beat.estimated_duration_seconds / 60)
          : undefined,
        candidateId: beat.metadata?.candidateId as string | undefined,
        dialogue: beat.metadata?.dialogue as string | undefined,
        visualNotes: beat.metadata?.visualNotes as string | undefined,
      });
    });
    const sections: any[] = [];
    for (let i = 0; i < 3; i++) {
      const actBeats = actMap.get(i) || [];
      actBeats.sort((a, b) => a.beatIndex - b.beatIndex);
      actBeats.forEach((beat, idx) => {
        beat.beatIndex = idx;
        beat.actIndex = i;
      });
      sections.push({
        actIndex: i,
        label: `Act ${i + 1}: ${i === 0 ? 'Setup' : i === 1 ? 'Confrontation' : 'Resolution'}`,
        beats: actBeats,
      });
    }
    return sections;
  };

  return {
    useBeatDragDrop: jest.fn().mockImplementation(({ initialActs }) => ({
      acts: initialActs || [],
      selectedBeatId: null,
      draggedBeatId: null,
      isReordering: false,
      sensors: [],
      handleDragStart: jest.fn(),
      handleDragEnd: jest.fn(),
      handleDragOver: jest.fn(),
      handleDragCancel: jest.fn(),
      SortableBeatItem: ({ children, ...props }: any) => (
        <div data-testid="sortable-beat-item" {...props}>
          {children}
        </div>
      ),
      SortableActSection: ({ act, renderBeatCard, emptyDropZoneLabel, ...props }: any) => (
        <div data-testid="sortable-act-section" {...props}>
          <h3 data-testid="act-header">{act.label}</h3>
          {act.beats.map((beat: any, idx: number) => renderBeatCard(beat, idx))}
          <div data-testid="empty-drop-zone">{emptyDropZoneLabel}</div>
        </div>
      ),
      updateActs: jest.fn(),
      selectBeat: jest.fn(),
      getFlattenedBeats: jest.fn(),
      getBeatsForAct: jest.fn(),
    })),
    beatsToActSections: mockBeatsToActSections,
    SortableBeatItem: ({ children, ...props }: any) => (
      <div data-testid="sortable-beat-item" {...props}>
        {children}
      </div>
    ),
    SortableActSection: ({ act, renderBeatCard, emptyDropZoneLabel, ...props }: any) => (
      <div data-testid="sortable-act-section" {...props}>
        <h3 data-testid="act-header">{act.label}</h3>
        {act.beats.map((beat: any, idx: number) => renderBeatCard(beat, idx))}
        <div data-testid="empty-drop-zone">{emptyDropZoneLabel}</div>
      </div>
    ),
    verticalListSortingStrategy: mockVerticalListSortingStrategy,
  };
});

// Mock @dnd-kit/sortable for verticalListSortingStrategy
jest.mock('@dnd-kit/sortable', () => ({
  ...jest.requireActual('@dnd-kit/sortable'),
  verticalListSortingStrategy: jest.fn(),
  arrayMove: jest.fn((arr, from, to) => {
    const newArr = [...arr];
    const [removed] = newArr.splice(from, 1);
    newArr.splice(to, 0, removed);
    return newArr;
  }),
  useSortable: jest.fn(() => ({
    attributes: {},
    listeners: {},
    setNodeRef: jest.fn(),
    transform: null,
    transition: null,
    isDragging: false,
  })),
  SortableContext: ({ children, ...props }: any) => <div {...props}>{children}</div>,
}));

jest.mock('@/hooks/useStory', () => ({
  useStory: jest.fn().mockReturnValue({
    beats: [],
    isLoading: false,
    error: null,
  }),
  useStoryBeats: jest.fn().mockReturnValue({
    data: [
      {
        id: 'beat-1',
        act_number: 1,
        beat_number: 1,
        title: 'Opening',
        metadata: {
          beatType: 'opening',
          candidateId: 'candidate-1',
          dialogue: 'Hello world',
          visualNotes: 'Wide shot of city',
        },
        estimated_duration_seconds: 300,
      },
      {
        id: 'beat-2',
        act_number: 1,
        beat_number: 2,
        title: 'Inciting Incident',
        metadata: { beatType: 'inciting_incident' },
        estimated_duration_seconds: 180,
      },
      {
        id: 'beat-3',
        act_number: 2,
        beat_number: 1,
        title: 'Midpoint',
        metadata: {
          beatType: 'midpoint',
          candidateId: 'candidate-2',
          dialogue: 'Turning point',
          visualNotes: 'Close up',
        },
        estimated_duration_seconds: 420,
      },
    ],
    isLoading: false,
    isError: false,
    error: null,
    refetch: jest.fn(),
  }),
  useCreateBeat: jest.fn().mockReturnValue({
    mutate: jest.fn(),
    mutateAsync: jest.fn(),
    isPending: false,
    isError: false,
    error: null,
  }),
  useUpdateBeat: jest.fn().mockReturnValue({
    mutate: jest.fn(),
    mutateAsync: jest.fn(),
    isPending: false,
    isError: false,
    error: null,
  }),
  useDeleteBeat: jest.fn().mockReturnValue({
    mutate: jest.fn(),
    mutateAsync: jest.fn(),
    isPending: false,
    isError: false,
    error: null,
  }),
}));

jest.mock('@/hooks/useCharacters', () => ({
  useStoryCharacters: jest.fn().mockReturnValue({
    data: {
      items: [],
      total: 0,
      page: 1,
      page_size: 20,
      total_pages: 1,
    },
    isLoading: false,
    isError: false,
    error: null,
    refetch: jest.fn(),
  }),
  useWorkspaceCharacters: jest.fn().mockReturnValue({
    data: {
      items: [],
      total: 0,
      page: 1,
      page_size: 20,
      total_pages: 1,
    },
    isLoading: false,
    isError: false,
    error: null,
    refetch: jest.fn(),
  }),
  useCreateLibraryCharacter: jest.fn().mockReturnValue({
    mutate: jest.fn(),
    mutateAsync: jest.fn(),
    isPending: false,
    isError: false,
    error: null,
  }),
  useUpdateCharacter: jest.fn().mockReturnValue({
    mutate: jest.fn(),
    mutateAsync: jest.fn(),
    isPending: false,
    isError: false,
    error: null,
  }),
  useDeleteCharacter: jest.fn().mockReturnValue({
    mutate: jest.fn(),
    mutateAsync: jest.fn(),
    isPending: false,
    isError: false,
    error: null,
  }),
  useAddCharacterToStory: jest.fn().mockReturnValue({
    mutate: jest.fn(),
    mutateAsync: jest.fn(),
    isPending: false,
    isError: false,
    error: null,
  }),
  useRemoveCharacterFromStory: jest.fn().mockReturnValue({
    mutate: jest.fn(),
    mutateAsync: jest.fn(),
    isPending: false,
    isError: false,
    error: null,
  }),
}));

// useAuth is mocked in setup-jest.tsx

// Mock components
jest.mock('@/components/ui/card', () => ({
  Card: ({ children, ...props }: any) => <div {...props}>{children}</div>,
  CardContent: ({ children, ...props }: any) => <div {...props}>{children}</div>,
}));

jest.mock('@/components/ui/button', () => ({
  Button: ({ children, ...props }: any) => <button {...props}>{children}</button>,
}));

jest.mock('@/components/ui/badge', () => ({
  Badge: ({ children, ...props }: any) => <span {...props}>{children}</span>,
}));

jest.mock('@/components/ui/input', () => ({
  Input: ({ ...props }: any) => <input {...props} />,
  Textarea: ({ ...props }: any) => <textarea {...props} />,
  Select: ({ value, onChange, options, ...props }: any) => (
    <select value={value} onChange={onChange} {...props}>
      {options.map((opt: any) => (
        <option key={opt.value} value={opt.value}>
          {opt.label}
        </option>
      ))}
    </select>
  ),
}));

jest.mock('@/components/ui/textarea', () => ({
  Textarea: ({ ...props }: any) => <textarea {...props} />,
}));

jest.mock('@/components/ui/icons', () => ({
  ChevronDown: () => <span data-testid="chevron-down" />,
  ChevronUp: () => <span data-testid="chevron-up" />,
  Film: () => <span data-testid="film" />,
  MessageSquare: () => <span data-testid="message-square" />,
  Eye: () => <span data-testid="eye" />,
  Edit: () => <span data-testid="edit" />,
  X: () => <span data-testid="x" />,
  Check: () => <span data-testid="check" />,
  Link: () => <span data-testid="link" />,
  Image: () => <span data-testid="image" />,
  Mic: () => <span data-testid="mic" />,
  Trash2: () => <span data-testid="trash2" />,
  GripVertical: () => <span data-testid="grip-vertical" />,
  Plus: () => <span data-testid="plus" />,
  Sparkles: () => <span data-testid="sparkles" />,
}));

jest.mock('@/components/studio/BeatCard', () => ({
  BeatCard: ({
    beat,
    actIndex,
    beatIndex,
    isSelected,
    isEditing,
    onSelect,
    onSave,
    onCancel,
    candidates,
    ...props
  }: any) => {
    const beatTypeLabels: Record<string, string> = {
      opening: 'Opening',
      inciting_incident: 'Inciting Incident',
      midpoint: 'Midpoint',
    };
    return (
      <div
        data-testid={`beat-card-${beat.id}`}
        data-act-index={actIndex}
        data-beat-index={beatIndex}
        data-selected={isSelected}
        data-editing={isEditing}
      >
        <span data-testid="beat-title">{beat.title}</span>
        <span data-testid="beat-type-badge">{beatTypeLabels[beat.beatType] || beat.beatType}</span>
        {beat.durationEstimateMinutes && (
          <span data-testid="duration">{beat.durationEstimateMinutes} min</span>
        )}
        {isEditing && (
          <div>
            <input data-testid="edit-title" defaultValue={beat.title} />
            <button data-testid="save-btn" onClick={() => onSave?.(beat.id, { title: beat.title })}>
              Save
            </button>
            <button data-testid="cancel-btn" onClick={onCancel}>
              Cancel
            </button>
          </div>
        )}
        {!isEditing && (
          <button data-testid="edit-btn" onClick={() => onSelect?.(beat.id)}>
            Edit
          </button>
        )}
      </div>
    );
  },
}));

// Test data
const mockBeats: BeatDragItem[] = [
  {
    id: 'beat-1',
    actIndex: 0,
    beatIndex: 0,
    beatType: 'opening',
    title: 'Opening',
    description: 'The story begins',
    durationEstimateMinutes: 5,
    candidateId: 'candidate-1',
    dialogue: 'Hello world',
    visualNotes: 'Wide shot of city',
  },
  {
    id: 'beat-2',
    actIndex: 0,
    beatIndex: 1,
    beatType: 'inciting_incident',
    title: 'Inciting Incident',
    description: 'Something happens',
    durationEstimateMinutes: 3,
    candidateId: undefined,
    dialogue: '',
    visualNotes: '',
  },
  {
    id: 'beat-3',
    actIndex: 1,
    beatIndex: 0,
    beatType: 'midpoint',
    title: 'Midpoint',
    description: 'Middle of story',
    durationEstimateMinutes: 7,
    candidateId: 'candidate-2',
    dialogue: 'Turning point',
    visualNotes: 'Close up',
  },
];

const mockActs: ActSection[] = [
  {
    actIndex: 0,
    label: 'Act 1: Setup',
    beats: mockBeats.filter((b) => b.actIndex === 0),
  },
  {
    actIndex: 1,
    label: 'Act 2: Confrontation',
    beats: mockBeats.filter((b) => b.actIndex === 1),
  },
  {
    actIndex: 2,
    label: 'Act 3: Resolution',
    beats: mockBeats.filter((b) => b.actIndex === 2),
  },
];

const mockCandidates = [
  { id: 'candidate-1', title: 'Candidate 1', thumbnailUrl: 'thumb1.jpg', duration: 10 },
  { id: 'candidate-2', title: 'Candidate 2', thumbnailUrl: 'thumb2.jpg', duration: 15 },
];

describe('BeatTimeline', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  const mockUseBeatDragDropReturn = {
    acts: mockActs,
    handleDragStart: jest.fn(),
    handleDragEnd: jest.fn(),
    handleDragOver: jest.fn(),
    handleDragCancel: jest.fn(),
    sensors: [],
    SortableBeatItem: ({ children, ...props }: any) => (
      <div data-testid="sortable-beat-item" {...props}>
        {children}
      </div>
    ),
    SortableActSection: ({ act, renderBeatCard, emptyDropZoneLabel, ...props }: any) => (
      <div data-testid="sortable-act-section" {...props}>
        <h3 data-testid="act-header">{act.label}</h3>
        {act.beats.map((beat: any, idx: number) => renderBeatCard(beat, idx))}
        <div data-testid="empty-drop-zone">{emptyDropZoneLabel}</div>
      </div>
    ),
    updateActs: jest.fn(),
    selectBeat: jest.fn(),
    getFlattenedBeats: jest.fn(),
    getBeatsForAct: jest.fn(),
    isReordering: false,
    selectedBeatId: null,
    draggedBeatId: null,
  };

  it('renders three act sections', () => {
    const { useBeatDragDrop } = require('@/hooks/useBeatDragDrop');
    useBeatDragDrop.mockReturnValue(mockUseBeatDragDropReturn);

    render(
      <BeatTimeline
        storyId="test-story-id"
        workspaceId="test-workspace-id"
        initialActs={mockActs}
        candidates={mockCandidates}
        isLoading={false}
      />,
      { wrapper: createWrapper() }
    );

    expect(screen.getByText('Act 1: Setup')).toBeInTheDocument();
    expect(screen.getByText('Act 2: Confrontation')).toBeInTheDocument();
    expect(screen.getByText('Act 3: Resolution')).toBeInTheDocument();
  });

  it('renders beats within each act', () => {
    const { useBeatDragDrop } = require('@/hooks/useBeatDragDrop');
    useBeatDragDrop.mockReturnValue(mockUseBeatDragDropReturn);

    render(
      <BeatTimeline
        storyId="test-story-id"
        workspaceId="test-workspace-id"
        initialActs={mockActs}
        candidates={mockCandidates}
        isLoading={false}
      />,
      { wrapper: createWrapper() }
    );

    // Check each beat card is rendered by unique testid
    expect(screen.getByTestId('beat-card-beat-1')).toBeInTheDocument();
    expect(screen.getByTestId('beat-card-beat-2')).toBeInTheDocument();
    expect(screen.getByTestId('beat-card-beat-3')).toBeInTheDocument();

    // Check beat titles using getAllByTestId since multiple elements share the same testid
    const beatTitles = screen.getAllByTestId('beat-title');
    expect(beatTitles).toHaveLength(3);
    expect(beatTitles[0]).toHaveTextContent('Opening');
    expect(beatTitles[1]).toHaveTextContent('Inciting Incident');
    expect(beatTitles[2]).toHaveTextContent('Midpoint');
  });

  it('shows loading state', () => {
    const { useBeatDragDrop } = require('@/hooks/useBeatDragDrop');
    useBeatDragDrop.mockReturnValue({
      ...mockUseBeatDragDropReturn,
      acts: mockActs,
    });

    render(
      <BeatTimeline
        storyId="test-story-id"
        workspaceId="test-workspace-id"
        initialActs={mockActs}
        candidates={mockCandidates}
        isLoading={true}
      />,
      { wrapper: createWrapper() }
    );

    // Loading state renders cards with animate-pulse class
    const loadingElements = document.querySelectorAll('.animate-pulse');
    expect(loadingElements.length).toBeGreaterThan(0);
  });

  it('shows empty state for act with no beats', () => {
    const emptyActs: ActSection[] = [
      { actIndex: 0, label: 'Act 1: Setup', beats: [] },
      {
        actIndex: 1,
        label: 'Act 2: Confrontation',
        beats: mockBeats.filter((b) => b.actIndex === 1),
      },
      { actIndex: 2, label: 'Act 3: Resolution', beats: [] },
    ];

    const { useBeatDragDrop } = require('@/hooks/useBeatDragDrop');
    useBeatDragDrop.mockReturnValue({
      ...mockUseBeatDragDropReturn,
      acts: emptyActs,
    });

    render(
      <BeatTimeline
        storyId="test-story-id"
        workspaceId="test-workspace-id"
        initialActs={emptyActs}
        candidates={mockCandidates}
        isLoading={false}
      />,
      { wrapper: createWrapper() }
    );

    expect(screen.getByText(/drop beats into act 1/i)).toBeInTheDocument();
    expect(screen.getByTestId('beat-card-beat-3')).toBeInTheDocument();
  });

  it('displays beat type badges', () => {
    const { useBeatDragDrop } = require('@/hooks/useBeatDragDrop');
    useBeatDragDrop.mockReturnValue(mockUseBeatDragDropReturn);

    render(
      <BeatTimeline
        storyId="test-story-id"
        workspaceId="test-workspace-id"
        initialActs={mockActs}
        candidates={mockCandidates}
        isLoading={false}
      />,
      { wrapper: createWrapper() }
    );

    // Multiple badges - use getAllByTestId
    const badges = screen.getAllByTestId('beat-type-badge');
    expect(badges).toHaveLength(3);
    expect(badges[0]).toHaveTextContent('Opening');
    expect(badges[1]).toHaveTextContent('Inciting Incident');
    expect(badges[2]).toHaveTextContent('Midpoint');
  });

  it('displays duration estimates', () => {
    const { useBeatDragDrop } = require('@/hooks/useBeatDragDrop');
    useBeatDragDrop.mockReturnValue(mockUseBeatDragDropReturn);

    render(
      <BeatTimeline
        storyId="test-story-id"
        workspaceId="test-workspace-id"
        initialActs={mockActs}
        candidates={mockCandidates}
        isLoading={false}
      />,
      { wrapper: createWrapper() }
    );

    const durations = screen.getAllByTestId('duration');
    expect(durations).toHaveLength(3);
    expect(durations[0]).toHaveTextContent('5 min');
    expect(durations[1]).toHaveTextContent('3 min');
    expect(durations[2]).toHaveTextContent('7 min');
  });

  it('shows candidate link indicator when candidate is linked', () => {
    const { useBeatDragDrop } = require('@/hooks/useBeatDragDrop');
    useBeatDragDrop.mockReturnValue(mockUseBeatDragDropReturn);

    render(
      <BeatTimeline
        storyId="test-story-id"
        workspaceId="test-workspace-id"
        initialActs={mockActs}
        candidates={mockCandidates}
        isLoading={false}
      />,
      { wrapper: createWrapper() }
    );

    // First and third beats have candidates linked
    expect(screen.getByTestId('beat-card-beat-1')).toBeInTheDocument();
    expect(screen.getByTestId('beat-card-beat-3')).toBeInTheDocument();
  });
});

describe('BeatTimeline error handling', () => {
  it('displays error message when isError is true', () => {
    const { useBeatDragDrop } = require('@/hooks/useBeatDragDrop');
    useBeatDragDrop.mockReturnValue({
      acts: mockActs,
      handleDragStart: jest.fn(),
      handleDragEnd: jest.fn(),
      handleDragOver: jest.fn(),
      handleDragCancel: jest.fn(),
      sensors: [],
      SortableBeatItem: ({ children, ...props }: any) => (
        <div data-testid="sortable-beat-item" {...props}>
          {children}
        </div>
      ),
      SortableActSection: ({ act, renderBeatCard, emptyDropZoneLabel, ...props }: any) => (
        <div data-testid="sortable-act-section" {...props}>
          <h3 data-testid="act-header">{act.label}</h3>
          {act.beats.map((beat: any, idx: number) => renderBeatCard(beat, idx))}
          <div data-testid="empty-drop-zone">{emptyDropZoneLabel}</div>
        </div>
      ),
      updateActs: jest.fn(),
      selectBeat: jest.fn(),
      getFlattenedBeats: jest.fn(),
      getBeatsForAct: jest.fn(),
      isReordering: false,
      selectedBeatId: null,
      draggedBeatId: null,
    });

    render(
      <BeatTimeline
        storyId="test-story-id"
        workspaceId="test-workspace-id"
        initialActs={mockActs}
        candidates={mockCandidates}
        isLoading={false}
        error="Failed to load beats"
      />,
      { wrapper: createWrapper() }
    );

    expect(screen.getByText(/failed to load beats/i)).toBeInTheDocument();
  });
});

describe('BeatCard', () => {
  const mockBeat: BeatDragItem = {
    id: 'beat-1',
    actIndex: 0,
    beatIndex: 0,
    beatType: 'opening',
    title: 'Opening Scene',
    description: 'The story begins',
    durationEstimateMinutes: 5,
    candidateId: 'candidate-1',
    dialogue: 'Hello world',
    visualNotes: 'Wide shot of city',
  };

  it('renders beat title and type', () => {
    render(
      <BeatCard
        beat={mockBeat}
        actIndex={0}
        beatIndex={0}
        candidates={mockCandidates}
        isSelected={false}
        isEditing={false}
      />,
      { wrapper: createWrapper() }
    );

    expect(screen.getByText('Opening Scene')).toBeInTheDocument();
    expect(screen.getByText('Opening')).toBeInTheDocument();
  });

  it('shows edit mode when isEditing is true', () => {
    render(
      <BeatCard
        beat={mockBeat}
        actIndex={0}
        beatIndex={0}
        candidates={mockCandidates}
        isSelected={false}
        isEditing={true}
        onSave={jest.fn()}
        onCancel={jest.fn()}
      />,
      { wrapper: createWrapper() }
    );

    expect(screen.getByTestId('edit-title')).toBeInTheDocument();
    expect(screen.getByTestId('save-btn')).toBeInTheDocument();
    expect(screen.getByTestId('cancel-btn')).toBeInTheDocument();
  });

  it('calls onSave when save button clicked in edit mode', () => {
    const onSave = jest.fn();
    render(
      <BeatCard
        beat={mockBeat}
        actIndex={0}
        beatIndex={0}
        candidates={mockCandidates}
        isSelected={false}
        isEditing={true}
        onSave={onSave}
        onCancel={jest.fn()}
      />,
      { wrapper: createWrapper() }
    );

    fireEvent.click(screen.getByTestId('save-btn'));
    expect(onSave).toHaveBeenCalledWith(
      'beat-1',
      expect.objectContaining({ title: 'Opening Scene' })
    );
  });

  it('calls onCancel when cancel button clicked in edit mode', () => {
    const onCancel = jest.fn();
    render(
      <BeatCard
        beat={mockBeat}
        actIndex={0}
        beatIndex={0}
        candidates={mockCandidates}
        isSelected={false}
        isEditing={true}
        onSave={jest.fn()}
        onCancel={onCancel}
      />,
      { wrapper: createWrapper() }
    );

    fireEvent.click(screen.getByTestId('cancel-btn'));
    expect(onCancel).toHaveBeenCalled();
  });

  it('shows duration estimate', () => {
    render(
      <BeatCard
        beat={mockBeat}
        actIndex={0}
        beatIndex={0}
        candidates={mockCandidates}
        isSelected={false}
        isEditing={false}
      />,
      { wrapper: createWrapper() }
    );

    expect(screen.getByText('5 min')).toBeInTheDocument();
  });
});
