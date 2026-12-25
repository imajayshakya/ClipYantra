'use client';

import { useState } from 'react';
import { AlertCircle, Loader2 } from '@/components/ui/icons';
import { Button } from '@/components/ui/button';
import { Card } from '@/components/ui/card';
import { Label } from '@/components/ui/label';
import { useConnectSocialAccount, ConnectSocialAccountRequest } from '@/hooks/usePublishing';

interface OAuthConnectProps {
  className?: string;
  onSuccess?: () => void;
  onCancel?: () => void;
}

const PLATFORMS: Array<{
  id: 'instagram' | 'facebook' | 'youtube';
  label: string;
  color: string;
  icon: string;
}> = [
  {
    id: 'instagram',
    label: 'Instagram',
    color: 'bg-gradient-to-br from-purple-400 via-pink-500 to-red-500',
    icon: 'Camera',
  },
  {
    id: 'facebook',
    label: 'Facebook',
    color: 'bg-blue-600',
    icon: 'Users',
  },
  {
    id: 'youtube',
    label: 'YouTube',
    color: 'bg-red-600',
    icon: 'Play',
  },
];

export function OAuthConnect({ className, onSuccess, onCancel }: OAuthConnectProps) {
  const [selectedPlatform, setSelectedPlatform] = useState<
    'instagram' | 'facebook' | 'youtube' | null
  >(null);
  const connectMutation = useConnectSocialAccount();

  const handleConnect = async () => {
    if (!selectedPlatform) return;
    const data: ConnectSocialAccountRequest = {
      platform: selectedPlatform,
      redirect_uri: 'http://localhost:3000/publishing/oauth/callback',
    };
    try {
      const result = await connectMutation.mutateAsync(data);
      if (result.authorization_url) {
        window.location.href = result.authorization_url;
      }
      onSuccess?.();
    } catch (err) {
      // Error handled by mutation state
    }
  };

  const platformLabelMap: Record<string, string> = {
    instagram: 'Instagram',
    facebook: 'Facebook',
    youtube: 'YouTube',
  };

  return (
    <Card className={className} padding="md">
      <div className="space-y-5">
        <div>
          <h2 className="text-lg font-semibold text-surface-900 dark:text-surface-100">
            Connect Social Account
          </h2>
          <p className="mt-1 text-sm text-surface-500 dark:text-surface-400">
            Choose a platform to connect your account via OAuth.
          </p>
        </div>

        <Label className="mb-2 block text-sm font-medium">Platform</Label>
        <div className="grid grid-cols-3 gap-3">
          {PLATFORMS.map((platform) => (
            <Button
              key={platform.id}
              variant="outline"
              size="lg"
              className={`flex w-full items-center justify-center gap-3 ${selectedPlatform === platform.id ? 'ring-2 ring-brand-600' : 'border-surface-300 hover:border-brand-600'}`}
              disabled={connectMutation.isPending}
              onClick={() => setSelectedPlatform(platform.id)}
            >
              <span
                className={`flex h-8 w-8 items-center justify-center rounded-full ${platform.color} shrink-0 text-white`}
              >
                {platform.icon.charAt(0).toUpperCase()}
              </span>
              <div className="text-left">
                <span className="text-sm font-medium text-surface-900 dark:text-surface-100">
                  {platform.label}
                </span>
              </div>
            </Button>
          ))}
        </div>

        {selectedPlatform && (
          <div className="flex items-center gap-2 rounded-lg border border-brand-100 bg-brand-50 p-3 dark:border-brand-800/30 dark:bg-brand-900/10">
            <span className="text-sm text-brand-700 dark:text-brand-300">
              {platformLabelMap[selectedPlatform]} selected. Click &quot;Connect&quot; to authorize.
            </span>
          </div>
        )}

        <div className="flex items-center justify-between pt-4">
          {connectMutation.isPending && (
            <Button variant="outline" size="sm" disabled>
              <Loader2 className="mr-2 h-4 w-4 animate-spin" />
              Connecting...
            </Button>
          )}
          <Button
            variant="outline"
            size="sm"
            onClick={onCancel}
            disabled={!selectedPlatform || connectMutation.isPending}
          >
            Cancel
          </Button>
          <Button onClick={handleConnect} disabled={!selectedPlatform || connectMutation.isPending}>
            Connect{selectedPlatform ? ` ${platformLabelMap[selectedPlatform]}` : ''}
          </Button>
        </div>

        {connectMutation.isError && (
          <div className="flex items-center gap-2 rounded-lg border border-red-100 bg-red-50 p-3 dark:border-red-800/30 dark:bg-red-900/10">
            <AlertCircle className="h-4 w-4 text-red-600 dark:text-red-400" />
            <span className="text-sm text-red-700 dark:text-red-400">
              Connection failed. Please try again.
            </span>
          </div>
        )}
      </div>
    </Card>
  );
}

export default OAuthConnect;
