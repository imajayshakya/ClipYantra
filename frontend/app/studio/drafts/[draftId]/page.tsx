// Clip Studio Editor Page - Route for editing a draft

'use client';

import React from 'react';
import { useParams } from 'next/navigation';
import { EditorShell } from '@/components/editor/EditorShell';

export default function DraftEditorPage() {
  const params = useParams();
  const draftId = params.draftId as string;

  return (
    <div className="editor-page">
      <EditorShell draftId={draftId} />
    </div>
  );
}