'use client';

import React from 'react';

export type BrollPolicy = 'skip' | 'placeholder' | 'error';

interface BrollTrackProps {
  missing?: boolean;
  policy: BrollPolicy;
  onPolicyChange: (policy: BrollPolicy) => void;
}

export function BrollTrack({ missing = false, policy, onPolicyChange }: BrollTrackProps) {
  return (
    <div className="broll-track" role="region" aria-label="B-roll track">
      <label htmlFor="broll-policy">Missing B-roll policy</label>
      <select
        id="broll-policy"
        value={policy}
        onChange={event => onPolicyChange(event.target.value as BrollPolicy)}
      >
        <option value="skip">Skip</option>
        <option value="placeholder">Placeholder</option>
        <option value="error">Error</option>
      </select>
      {missing && (
        <p role="status" data-testid="broll-fail-soft-status">
          {policy === 'skip' && 'B-roll missing: core render will continue.'}
          {policy === 'placeholder' && 'B-roll missing: placeholder gap will be shown.'}
          {policy === 'error' && 'B-roll missing: render will be blocked.'}
        </p>
      )}
    </div>
  );
}
