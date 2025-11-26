import { useState, useCallback, useEffect } from 'react';

interface UseAIAnalysisReturn {
  analysis: string | null;
  loading: boolean;
  error: string | null;
  cached: boolean;
  refetch: () => void;
}

const analysisCache = new Map<string, { response: string; timestamp: number }>();
const CACHE_TTL = 3600000; // 1 hour in milliseconds

export const useAIAnalysis = (alertId: string, backendUrl: string): UseAIAnalysisReturn => {
  const [analysis, setAnalysis] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [cached, setCached] = useState(false);

  const fetchAnalysis = useCallback(async () => {
    if (!alertId) {
      setAnalysis(null);
      setError(null);
      return;
    }

    setLoading(true);
    setError(null);
    setCached(false);

    try {
      // Check local cache first
      const cachedData = analysisCache.get(alertId);
      if (cachedData && Date.now() - cachedData.timestamp < CACHE_TTL) {
        setAnalysis(cachedData.response);
        setCached(true);
        setLoading(false);
        return;
      }

      // Fetch from backend
      const baseUrl = backendUrl.replace(/^ws/, 'http');
      const response = await fetch(`${baseUrl}/api/alerts/${alertId}/analyze`);

      if (!response.ok) {
        throw new Error(`HTTP ${response.status}: ${response.statusText}`);
      }

      const data = await response.json();

      // Store in local cache
      analysisCache.set(alertId, {
        response: data.analysis,
        timestamp: Date.now(),
      });

      setAnalysis(data.analysis);
      setCached(data.cached ?? false);
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : 'Unknown error occurred';
      setError(errorMessage);
      console.error('Failed to fetch AI analysis:', err);
    } finally {
      setLoading(false);
    }
  }, [alertId, backendUrl]);

  return {
    analysis,
    loading,
    error,
    cached,
    refetch: fetchAnalysis,
  };
};
