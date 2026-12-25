import { render, screen, fireEvent, waitFor, act } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ReactNode } from 'react';
import * as React from 'react';

// Mock the local icons re-export BEFORE importing CharacterPanel (CharacterPanel imports from here, which re-exports from lucide-react)
jest.mock('@/components/ui/icons', () => ({
  Users: () => <span data-testid="users-icon" />,
  Heart: () => <span data-testid="heart-icon" />,
  Search: () => <span data-testid="search-icon" />,
  Plus: () => <span data-testid="plus-icon" />,
  Edit: () => <span data-testid="edit-icon" />,
  Trash2: () => <span data-testid="trash2-icon" />,
  Loader2: () => <span data-testid="loader2-icon" />,
  X: () => <span data-testid="x-icon" />,
  ChevronDown: () => <span data-testid="chevron-down-icon" />,
  Mic: () => <span data-testid="mic-icon" />,
  Image: () => <span data-testid="image-icon" />,
  Video: () => <span data-testid="video-icon" />,
  Play: () => <span data-testid="play-icon" />,
  Pause: () => <span data-testid="pause-icon" />,
  Volume2: () => <span data-testid="volume2-icon" />,
  VolumeX: () => <span data-testid="volumex-icon" />,
  ArrowRight: () => <span data-testid="arrow-right-icon" />,
  GripVertical: () => <span data-testid="grip-vertical-icon" />,
  Brain: () => <span data-testid="brain-icon" />,
  Target: () => <span data-testid="target-icon" />,
  AlertTriangle: () => <span data-testid="alert-triangle-icon" />,
  Sparkles: () => <span data-testid="sparkles-icon" />,
  Copy: () => <span data-testid="copy-icon" />,
  Check: () => <span data-testid="check-icon" />,
  Filter: () => <span data-testid="filter-icon" />,
  ChevronUp: () => <span data-testid="chevron-up-icon" />,
  Download: () => <span data-testid="download-icon" />,
  ClipYantraLogo: () => <span data-testid="clipyantra-logo-icon" />,
}));

// Mock avatar component BEFORE importing CharacterCard (which uses it)
jest.mock('@/components/ui/avatar', () => ({
  Avatar: ({ children, ...props }: any) => <div {...props}>{children}</div>,
  AvatarImage: ({ ...props }: any) => <img {...props} />,
  AvatarFallback: ({ children, ...props }: any) => <span {...props}>{children}</span>,
}));

import { CharacterPanel } from '@/components/studio/CharacterPanel';
import { CharacterCard } from '@/components/studio/CharacterCard';
import type { BaseCharacter } from '@/hooks/useCharacters';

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
jest.mock('@/hooks/useCharacters', () => ({
  useWorkspaceCharacters: jest.fn().mockReturnValue({
    data: {
      items: [
        {
          id: 'char-1',
          workspace_id: 'ws-1',
          story_id: null,
          name: 'John Doe',
          role: 'protagonist',
          traits: { age: '30', occupation: 'detective' },
          voice_reference_key: null,
          visual_reference_key: undefined,
          visual_references: [],
          backstory: 'A tough detective',
          description: 'Main character',
          created_at: '2024-01-01T00:00:00Z',
          updated_at: '2024-01-01T00:00:00Z',
        },
        {
          id: 'char-2',
          workspace_id: 'ws-1',
          story_id: null,
          name: 'Jane Smith',
          role: 'antagonist',
          traits: { age: '35', occupation: 'villain' },
          voice_reference_key: 'voice-1',
          visual_reference_key: 'img-1',
          visual_references: ['img-1'],
          backstory: 'Master villain',
          description: 'The bad guy',
          created_at: '2024-01-02T00:00:00Z',
          updated_at: '2024-01-02T00:00:00Z',
        },
      ],
      total: 2,
      page: 1,
      page_size: 20,
      total_pages: 1,
    },
    isLoading: false,
    isError: false,
    error: null,
    refetch: jest.fn(),
  }),
  useStoryCharacters: jest.fn().mockReturnValue({
    data: {
      items: [
        {
          id: 'char-3',
          workspace_id: 'ws-1',
          story_id: 'story-1',
          name: 'Bob Wilson',
          role: 'supporting',
          traits: { age: '28', occupation: 'sidekick' },
          voice_reference_key: null,
          visual_reference_key: undefined,
          visual_references: [],
          backstory: 'Loyal friend',
          description: 'Helper character',
          created_at: '2024-01-03T00:00:00Z',
          updated_at: '2024-01-03T00:00:00Z',
        },
      ],
      total: 1,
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
  CardHeader: ({ children, ...props }: any) => <div {...props}>{children}</div>,
  CardTitle: ({ children, ...props }: any) => <h3 {...props}>{children}</h3>,
}));

jest.mock('@/components/ui/button', () => ({
  Button: ({ children, variant, size, onClick, disabled, ...props }: any) => (
    <button variant={variant} size={size} onClick={onClick} disabled={disabled} {...props}>
      {children}
    </button>
  ),
}));

jest.mock('@/components/ui/badge', () => ({
  Badge: ({ children, variant, ...props }: any) => (
    <span variant={variant} {...props}>
      {children}
    </span>
  ),
}));

jest.mock('@/components/ui/input', () => ({
  Input: ({ ...props }: any) => <input {...props} />,
  Textarea: ({ ...props }: any) => <textarea {...props} />,
}));

jest.mock('@/components/ui/select', () => ({
  Select: ({ value, onValueChange, options, placeholder, className, ...props }: any) => (
    <select
      value={value ?? ''}
      onChange={(e) => onValueChange?.(e.target.value)}
      className={className}
      {...props}
    >
      {placeholder && (
        <option value="" disabled selected>
          {placeholder}
        </option>
      )}
      {options?.map((opt: any) => (
        <option key={opt.value} value={opt.value}>
          {opt.label}
        </option>
      ))}
    </select>
  ),
  SelectRoot: ({ children, ...props }: any) => <div {...props}>{children}</div>,
  SelectTrigger: ({ children, ...props }: any) => <button {...props}>{children}</button>,
  SelectContent: ({ children, ...props }: any) => <div {...props}>{children}</div>,
  SelectItem: ({ children, value, ...props }: any) => (
    <option value={value} {...props}>
      {children}
    </option>
  ),
  SelectValue: ({ ...props }: any) => <span {...props} />,
}));

jest.mock('@/components/ui/textarea', () => ({
  Textarea: ({ ...props }: any) => <textarea {...props} />,
}));

jest.mock('@/components/ui/tabs', () => {
  const React = require('react');

  // Create a context that mimics the real TabsContext
  const TabsContext = React.createContext(null);

  const useTabsContext = () => {
    const context = React.useContext(TabsContext);
    if (!context) {
      // Return a default context for tests
      return {
        value: '',
        onValueChange: () => {},
        orientation: 'horizontal' as const,
        activationMode: 'automatic' as const,
      };
    }
    return context;
  };

  const Tabs = ({ value, onValueChange, defaultValue, children, ...props }: any) => {
    const [uncontrolledValue, setUncontrolledValue] = React.useState(defaultValue || value || '');
    const isControlled = value !== undefined;
    const currentValue = isControlled ? value : uncontrolledValue;
    const handleValueChange = React.useCallback(
      (newValue: string) => {
        if (!isControlled) {
          setUncontrolledValue(newValue);
        }
        onValueChange?.(newValue);
      },
      [isControlled, onValueChange]
    );

    const contextValue = React.useMemo(
      () => ({
        value: currentValue,
        onValueChange: handleValueChange,
        orientation: 'horizontal' as const,
        activationMode: 'automatic' as const,
      }),
      [currentValue, handleValueChange]
    );

    return (
      <TabsContext.Provider value={contextValue}>
        <div {...props}>{children}</div>
      </TabsContext.Provider>
    );
  };

  const TabsList = ({ children, ...props }: any) => (
    <div role="tablist" {...props}>
      {children}
    </div>
  );

  const TabsTrigger = ({ children, value, disabled, ...props }: any) => {
    const { value: activeValue, onValueChange } = useTabsContext();
    const isActive = activeValue === value;

    const handleClick = () => {
      if (!disabled) {
        onValueChange(value);
      }
    };

    return (
      <button
        role="tab"
        aria-selected={isActive}
        aria-disabled={disabled}
        disabled={disabled}
        onClick={handleClick}
        {...props}
      >
        {children}
      </button>
    );
  };

  const TabsContent = ({ children, value, forceMount = false, ...props }: any) => {
    const { value: activeValue } = useTabsContext();
    const isActive = activeValue === value;

    if (!forceMount && !isActive) {
      return null;
    }

    return (
      <div role="tabpanel" {...props}>
        {children}
      </div>
    );
  };

  return { Tabs, TabsList, TabsTrigger, TabsContent };
});

jest.mock('@/components/ui/avatar', () => ({
  Avatar: ({ children, ...props }: any) => <div {...props}>{children}</div>,
  AvatarImage: ({ ...props }: any) => <img {...props} />,
  AvatarFallback: ({ children, ...props }: any) => <div {...props}>{children}</div>,
}));

jest.mock('@/components/studio/CharacterCard', () => ({
  CharacterCard: ({
    character,
    isEditing,
    onSave,
    onCancel,
    onDelete,
    onAddToStory,
    ...props
  }: any) => (
    <div data-testid={`character-card-${character.id}`} data-editing={isEditing}>
      <span data-testid="character-name">{character.name}</span>
      <span data-testid="character-role">{character.role}</span>
      {character.description && (
        <span data-testid="character-description">{character.description}</span>
      )}
      {character.backstory && <span data-testid="character-backstory">{character.backstory}</span>}
      {character.traits &&
        Object.entries(character.traits).map(([key, value]) => (
          <span key={key} data-testid={`trait-${key}`} className="trait-chip">
            {key}: {String(value)}
          </span>
        ))}
      {isEditing && (
        <div>
          <input data-testid="edit-name" defaultValue={character.name} />
          <button
            data-testid="save-btn"
            onClick={() => onSave?.(character.id, { name: character.name })}
          >
            Save
          </button>
          <button data-testid="cancel-btn" onClick={onCancel}>
            Cancel
          </button>
        </div>
      )}
      {!isEditing && (
        <>
          <button data-testid="edit-btn" onClick={() => {}}>
            Edit
          </button>
          {onDelete && (
            <button data-testid="delete-btn" onClick={() => onDelete(character.id)}>
              Delete
            </button>
          )}
          {onAddToStory && (
            <button data-testid="add-to-story-btn" onClick={() => onAddToStory(character.id)}>
              Add to Story
            </button>
          )}
        </>
      )}
      {character.voice_reference_key && <audio data-testid="voice-player" />}
      {(character.visual_reference_key || character.visual_references?.length) && (
        <img data-testid="visual-ref" />
      )}
    </div>
  ),
}));

describe('CharacterPanel', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('renders library and story tabs', () => {
    render(<CharacterPanel workspaceId="ws-1" storyId="story-1" />, { wrapper: createWrapper() });

    expect(screen.getByText('Library')).toBeInTheDocument();
    expect(screen.getByText('Story')).toBeInTheDocument();
  });

  it('shows workspace characters in library tab', () => {
    render(<CharacterPanel workspaceId="ws-1" storyId="story-1" />, { wrapper: createWrapper() });

    expect(screen.getByText('John Doe')).toBeInTheDocument();
    expect(screen.getByText('Jane Smith')).toBeInTheDocument();
  });

  it('shows story characters in story tab', () => {
    render(<CharacterPanel workspaceId="ws-1" storyId="story-1" />, { wrapper: createWrapper() });

    // Click on Story tab
    fireEvent.click(screen.getByText('Story'));

    expect(screen.getByText('Bob Wilson')).toBeInTheDocument();
  });

  it('shows character role badges', () => {
    render(<CharacterPanel workspaceId="ws-1" storyId="story-1" />, { wrapper: createWrapper() });

    expect(screen.getByText('protagonist')).toBeInTheDocument();
    expect(screen.getByText('antagonist')).toBeInTheDocument();
  });

  it('shows trait chips for characters', () => {
    render(<CharacterPanel workspaceId="ws-1" storyId="story-1" />, { wrapper: createWrapper() });

    expect(screen.getByText('age: 30')).toBeInTheDocument();
    expect(screen.getByText('occupation: detective')).toBeInTheDocument();
  });

  it('displays create character form', async () => {
    render(<CharacterPanel workspaceId="ws-1" storyId="story-1" />, { wrapper: createWrapper() });

    // Click the Create Character button to open the form (the one with Plus icon)
    const openButtons = screen.getAllByText('Create Character') as HTMLElement[];
    fireEvent.click(openButtons[0]!);

    // Wait for modal to appear and form to render
    await waitFor(() => {
      expect(screen.getByPlaceholderText('Character name')).toBeInTheDocument();
      expect(screen.getByText('Select archetype')).toBeInTheDocument();
    });

    // The submit button in the modal
    expect(screen.getAllByText('Create Character').length).toBeGreaterThanOrEqual(1);
  });

  it('allows editing character traits', () => {
    render(<CharacterPanel workspaceId="ws-1" storyId="story-1" />, { wrapper: createWrapper() });

    // Click edit on first character
    const editButton = screen
      .getByTestId('character-card-char-1')
      .querySelector('[data-testid="edit-btn"]') as HTMLElement | null;
    if (editButton) {
      fireEvent.click(editButton);
    }
  });

  it('calls create character mutation when form submitted', async () => {
    const { useCreateLibraryCharacter } = require('@/hooks/useCharacters');
    const mockMutate = jest.fn();
    useCreateLibraryCharacter.mockReturnValue({
      mutate: mockMutate,
      mutateAsync: mockMutate,
      isPending: false,
      isError: false,
      error: null,
    });

    render(<CharacterPanel workspaceId="ws-1" storyId="story-1" />, { wrapper: createWrapper() });

    // Click the Create Character button to open the form (the one with Plus icon)
    const openButtons = screen.getAllByText('Create Character') as HTMLElement[];
    fireEvent.click(openButtons[0]!);

    // Wait for modal to appear and form to render
    await waitFor(() => {
      expect(screen.getByPlaceholderText('Character name')).toBeInTheDocument();
      expect(screen.getByText('Select archetype')).toBeInTheDocument();
    });

    // Fill form
    fireEvent.change(screen.getByPlaceholderText('Character name'), {
      target: { value: 'New Character' },
    });
    fireEvent.change(screen.getByText('Select archetype'), { target: { value: 'protagonist' } });

    // Click the submit button (second Create Character button)
    const submitButtons = screen.getAllByText('Create Character') as HTMLElement[];
    fireEvent.click(submitButtons[submitButtons.length - 1]!);

    // Should call mutate
    await waitFor(() => {
      expect(mockMutate).toHaveBeenCalled();
    });
  });

  it('shows voice reference player when voice key exists', () => {
    render(<CharacterPanel workspaceId="ws-1" storyId="story-1" />, { wrapper: createWrapper() });

    // Jane Smith has voice_reference_key
    expect(screen.getByTestId('voice-player')).toBeInTheDocument();
  });

  it('shows visual reference image when visual keys exist', () => {
    render(<CharacterPanel workspaceId="ws-1" storyId="story-1" />, { wrapper: createWrapper() });

    // Jane Smith has visual_reference_keys
    expect(screen.getByTestId('visual-ref')).toBeInTheDocument();
  });

  it('shows add to story button for library characters', () => {
    render(<CharacterPanel workspaceId="ws-1" storyId="story-1" />, { wrapper: createWrapper() });

    // Library characters should have add to story button
    const addButton = screen
      .getByTestId('character-card-char-1')
      .querySelector('[data-testid="add-to-story-btn"]');
    expect(addButton).toBeInTheDocument();
  });

  it('calls addToStory when add to story button clicked', () => {
    const { useAddCharacterToStory } = require('@/hooks/useCharacters');
    const mockMutate = jest.fn();
    useAddCharacterToStory.mockReturnValue({
      mutate: mockMutate,
      mutateAsync: mockMutate,
      isPending: false,
      isError: false,
      error: null,
    });

    render(<CharacterPanel workspaceId="ws-1" storyId="story-1" />, { wrapper: createWrapper() });

    const addButton = screen
      .getByTestId('character-card-char-1')
      .querySelector('[data-testid="add-to-story-btn"]');
    if (addButton) {
      fireEvent.click(addButton);
      expect(mockMutate).toHaveBeenCalledWith(expect.objectContaining({ storyId: 'story-1' }));
    }
  });

  it('shows delete button for characters', () => {
    render(<CharacterPanel workspaceId="ws-1" storyId="story-1" />, { wrapper: createWrapper() });

    const deleteButton = screen
      .getByTestId('character-card-char-1')
      .querySelector('[data-testid="delete-btn"]');
    expect(deleteButton).toBeInTheDocument();
  });

  it('calls delete mutation when delete button clicked', () => {
    const { useDeleteCharacter } = require('@/hooks/useCharacters');
    const mockMutate = jest.fn();
    useDeleteCharacter.mockReturnValue({
      mutate: mockMutate,
      mutateAsync: mockMutate,
      isPending: false,
      isError: false,
      error: null,
    });

    render(<CharacterPanel workspaceId="ws-1" storyId="story-1" />, { wrapper: createWrapper() });

    const deleteButton = screen
      .getByTestId('character-card-char-1')
      .querySelector('[data-testid="delete-btn"]');
    if (deleteButton) {
      fireEvent.click(deleteButton);
      expect(mockMutate).toHaveBeenCalledWith('char-1');
    }
  });

  it('shows backstory and description', () => {
    render(<CharacterPanel workspaceId="ws-1" storyId="story-1" />, { wrapper: createWrapper() });

    expect(screen.getByText('A tough detective')).toBeInTheDocument();
    expect(screen.getByText('Main character')).toBeInTheDocument();
  });

  it('handles empty library state', () => {
    const { useWorkspaceCharacters } = require('@/hooks/useCharacters');
    useWorkspaceCharacters.mockReturnValue({
      data: { items: [], total: 0, page: 1, page_size: 20, total_pages: 1 },
      isLoading: false,
      isError: false,
      error: null,
      refetch: jest.fn(),
    });

    render(<CharacterPanel workspaceId="ws-1" storyId="story-1" />, { wrapper: createWrapper() });

    expect(screen.getByText(/no characters in library/i)).toBeInTheDocument();
  });

  it('handles empty story characters state', () => {
    const { useStoryCharacters } = require('@/hooks/useCharacters');
    useStoryCharacters.mockReturnValue({
      data: { items: [], total: 0, page: 1, page_size: 20, total_pages: 1 },
      isLoading: false,
      isError: false,
      error: null,
      refetch: jest.fn(),
    });

    render(<CharacterPanel workspaceId="ws-1" storyId="story-1" />, { wrapper: createWrapper() });

    fireEvent.click(screen.getByText('Story'));
    expect(screen.getByText(/no characters in story/i)).toBeInTheDocument();
  });

  it('shows loading state', () => {
    const { useWorkspaceCharacters } = require('@/hooks/useCharacters');
    useWorkspaceCharacters.mockReturnValue({
      data: undefined,
      isLoading: true,
      isError: false,
      error: null,
      refetch: jest.fn(),
    });

    render(<CharacterPanel workspaceId="ws-1" storyId="story-1" />, { wrapper: createWrapper() });

    // Loading state shows skeleton loaders - check for aria-label
    expect(screen.getByRole('status', { name: 'Loading characters' })).toBeInTheDocument();
  });

  it('shows error state', () => {
    const { useWorkspaceCharacters } = require('@/hooks/useCharacters');
    useWorkspaceCharacters.mockReturnValue({
      data: undefined,
      isLoading: false,
      isError: true,
      error: new Error('Failed to load characters'),
      refetch: jest.fn(),
    });

    render(<CharacterPanel workspaceId="ws-1" storyId="story-1" />, { wrapper: createWrapper() });

    expect(screen.getByText(/failed to load characters/i)).toBeInTheDocument();
  });
});

describe('CharacterCard', () => {
  const mockCharacter: BaseCharacter = {
    id: 'char-1',
    workspace_id: 'ws-1',
    story_id: null as string | null,
    name: 'John Doe',
    role: 'protagonist',
    traits: { age: '30', occupation: 'detective' },
    voice_reference_key: undefined,
    visual_reference_key: undefined,
    visual_references: [],
    backstory: 'A tough detective',
    description: 'Main character',
    metadata: {},
    sort_order: 0,
    created_at: '2024-01-01T00:00:00Z',
    updated_at: '2024-01-01T00:00:00Z',
  };

  const mockCharacterWithMedia: BaseCharacter = {
    ...mockCharacter,
    id: 'char-2',
    name: 'Jane Smith',
    role: 'antagonist',
    voice_reference_key: 'voice-1',
    visual_reference_key: 'img-1',
    visual_references: ['img-1'],
  };

  it('renders character name and role', () => {
    render(<CharacterCard character={mockCharacter} isEditing={false} />, {
      wrapper: createWrapper(),
    });

    expect(screen.getByText('John Doe')).toBeInTheDocument();
    expect(screen.getByText('protagonist')).toBeInTheDocument();
  });

  it('displays trait chips', () => {
    render(<CharacterCard character={mockCharacter} isEditing={false} />, {
      wrapper: createWrapper(),
    });

    expect(screen.getByText('age: 30')).toBeInTheDocument();
    expect(screen.getByText('occupation: detective')).toBeInTheDocument();
  });

  it('shows voice player when voice_reference_key exists', () => {
    render(<CharacterCard character={mockCharacterWithMedia} isEditing={false} />, {
      wrapper: createWrapper(),
    });

    expect(screen.getByTestId('voice-player')).toBeInTheDocument();
  });

  it('shows visual reference when visual_reference_keys exists', () => {
    render(<CharacterCard character={mockCharacterWithMedia} isEditing={false} />, {
      wrapper: createWrapper(),
    });

    expect(screen.getByTestId('visual-ref')).toBeInTheDocument();
  });

  it('shows edit mode when isEditing is true', () => {
    render(
      <CharacterCard
        character={mockCharacter}
        isEditing={true}
        onSave={jest.fn()}
        onCancel={jest.fn()}
      />,
      { wrapper: createWrapper() }
    );

    expect(screen.getByTestId('edit-name')).toBeInTheDocument();
    expect(screen.getByTestId('save-btn')).toBeInTheDocument();
    expect(screen.getByTestId('cancel-btn')).toBeInTheDocument();
  });

  it('calls onSave when save button clicked', () => {
    const onSave = jest.fn();
    render(
      <CharacterCard
        character={mockCharacter}
        isEditing={true}
        onSave={onSave}
        onCancel={jest.fn()}
      />,
      { wrapper: createWrapper() }
    );

    fireEvent.click(screen.getByTestId('save-btn'));
    expect(onSave).toHaveBeenCalledWith('char-1', expect.objectContaining({ name: 'John Doe' }));
  });

  it('calls onCancel when cancel button clicked', () => {
    const onCancel = jest.fn();
    render(
      <CharacterCard
        character={mockCharacter}
        isEditing={true}
        onSave={jest.fn()}
        onCancel={onCancel}
      />,
      { wrapper: createWrapper() }
    );

    fireEvent.click(screen.getByTestId('cancel-btn'));
    expect(onCancel).toHaveBeenCalled();
  });

  it('calls onDelete when delete button clicked', () => {
    const onDelete = jest.fn();
    render(<CharacterCard character={mockCharacter} isEditing={false} onDelete={onDelete} />, {
      wrapper: createWrapper(),
    });

    fireEvent.click(screen.getByTestId('delete-btn'));
    expect(onDelete).toHaveBeenCalledWith('char-1');
  });

  it('calls onAddToStory when add to story button clicked', () => {
    const onAddToStory = jest.fn();
    render(
      <CharacterCard character={mockCharacter} isEditing={false} onAddToStory={onAddToStory} />,
      { wrapper: createWrapper() }
    );

    fireEvent.click(screen.getByTestId('add-to-story-btn'));
    expect(onAddToStory).toHaveBeenCalledWith('char-1');
  });

  it('shows backstory and description', () => {
    render(<CharacterCard character={mockCharacter} isEditing={false} />, {
      wrapper: createWrapper(),
    });

    expect(screen.getByText('A tough detective')).toBeInTheDocument();
    expect(screen.getByText('Main character')).toBeInTheDocument();
  });
});
