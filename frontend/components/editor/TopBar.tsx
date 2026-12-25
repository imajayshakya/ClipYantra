// TopBar - Header with draft identity, save state, undo/redo, export

'use client';

import React, { useState, useRef } from 'react';
import { useDraftContext } from './DraftProvider';
import { SaveIcon, UndoIcon, RedoIcon, DownloadIcon, MenuIcon, ChevronDownIcon } from 'lucide-react';

interface TopBarProps {
  onLayoutChange: (layout: 'full' | 'compact') => void;
}

export function TopBar({ onLayoutChange }: TopBarProps) {
  const { 
    draft, 
    isDirty, 
    forceSave, 
    undo, 
    redo, 
    canUndo, 
    canRedo,
    editorState 
  } = useDraftContext();

  const [isExportOpen, setIsExportOpen] = useState(false);
  const keyboardTriggered = useRef(false);

  const handleSave = async () => {
    await forceSave();
  };

  const handleExport = () => {
    // TODO: Implement export functionality
    console.log('Export draft:', draft?.id);
    setIsExportOpen(false);
  };

  const handleToggleExportMenu = (e?: React.MouseEvent | React.KeyboardEvent) => {
    if (keyboardTriggered.current && e?.type === 'click') {
      keyboardTriggered.current = false;
      return;
    }
    setIsExportOpen(prev => !prev);
  };

  const handleExportKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault();
      keyboardTriggered.current = true;
      handleToggleExportMenu(e);
    }
  };

  const handleCloseExportMenu = () => {
    setIsExportOpen(false);
  };

  // Close export menu on Escape key
  React.useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        handleCloseExportMenu();
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [handleCloseExportMenu]);

  const handleNewDraft = () => {
    // TODO: Navigate to create new draft
    console.log('New draft');
  };

  const handleOpenDraft = () => {
    // TODO: Open draft picker
    console.log('Open draft');
  };

  return (
    <header className="editor-topbar" role="banner">
      <div className="topbar-left">
        <button 
          className="topbar-menu-button"
          onClick={handleOpenDraft}
          aria-label="Open draft menu"
        >
          <MenuIcon size={20} />
        </button>
        
        <div className="topbar-draft-info">
          {draft ? (
            <>
              <h1 className="draft-title">{draft.name}</h1>
              <span className="draft-version">v{draft.version}</span>
            </>
          ) : (
            <h1 className="draft-title">Untitled Draft</h1>
          )}
        </div>
      </div>

      <div className="topbar-center">
        <div className="save-status" aria-live="polite">
          {isDirty ? (
            <span className="save-status dirty" title="Unsaved changes">
              <span className="dirty-indicator" aria-hidden="true" />
              Unsaved changes
            </span>
          ) : (
            <span className="save-status saved" title="All changes saved">
              <span className="saved-indicator" aria-hidden="true" />
              All changes saved
            </span>
          )}
        </div>
      </div>

      <div className="topbar-right">
        <div className="topbar-group">
          <button
            className="topbar-button"
            onClick={undo}
            disabled={!canUndo}
            aria-label="Undo"
            aria-disabled={!canUndo}
            title="Undo (Ctrl+Z)"
          >
            <UndoIcon size={24} />
          </button>
          <button
            className="topbar-button"
            onClick={redo}
            disabled={!canRedo}
            aria-label="Redo"
            aria-disabled={!canRedo}
            title="Redo (Ctrl+Shift+Z)"
          >
            <RedoIcon size={24} />
          </button>
        </div>

        <div className="topbar-divider" role="separator" />

        <div className="topbar-group">
          <button
            className="topbar-button"
            onClick={handleSave}
            disabled={!isDirty}
            aria-label="Save draft"
            aria-disabled={!isDirty}
            title={isDirty ? 'Save (Ctrl+S)' : 'Saved'}
          >
            <SaveIcon size={24} />
          </button>
        </div>

        <div className="topbar-divider" role="separator" />

        <div className="topbar-group">
          <div className="dropdown">
            <button
              className="topbar-button dropdown-trigger"
                        onClick={handleToggleExportMenu}
                        onKeyDown={handleExportKeyDown}
              aria-label="Export options"
              aria-haspopup="true"
                        aria-expanded={isExportOpen}
            >
              <DownloadIcon size={24} />
              <ChevronDownIcon size={24} />
            </button>
                    {isExportOpen && (
                      <div className="dropdown-menu" role="menu" onBlur={handleCloseExportMenu}>
                        <button className="dropdown-item" role="menuitem" onClick={handleExport}>
                          Export as MP4
                        </button>
                        <button className="dropdown-item" role="menuitem" onClick={handleCloseExportMenu}>
                          Export as GIF
                        </button>
                        <button className="dropdown-item" role="menuitem" onClick={handleCloseExportMenu}>
                          Export Project JSON
                        </button>
                      </div>
                    )}
          </div>
        </div>

        <div className="topbar-divider" role="separator" />

        <div className="topbar-group">
          <button
            className="topbar-button"
            onClick={handleNewDraft}
            aria-label="New draft"
            title="New Draft (Ctrl+N)"
          >
            <MenuIcon size={24} />
          </button>
        </div>
      </div>
    </header>
  );
}