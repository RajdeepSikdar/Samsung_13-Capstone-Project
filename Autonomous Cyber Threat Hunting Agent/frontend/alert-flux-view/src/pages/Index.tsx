import { useState, useEffect, useRef } from 'react';
import { Alert, AlertSource, ConfidenceLevel } from '@/types/alert';
import { AlertCard } from '@/components/AlertCard';
import { FilterBar } from '@/components/FilterBar';
import { ConnectionStatus } from '@/components/ConnectionStatus';
import { Shield, RefreshCw } from 'lucide-react';
import GraphsPanel from '@/components/GraphsPanel';
import { AIAnalysisModal } from '@/components/AIAnalysis';
import { useAIAnalysis } from '@/hooks/use-ai-analysis';

const MAX_ALERTS = 100;
const BACKEND_URL = import.meta.env.VITE_BACKEND_URL || 'ws://localhost:3001';

const Index = () => {
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [isConnected, setIsConnected] = useState(false);
  const [sourceFilter, setSourceFilter] = useState<AlertSource>('ALL');
  const [confidenceFilter, setConfidenceLevel] = useState<ConfidenceLevel>('ALL');
  const [searchQuery, setSearchQuery] = useState('');
  const [isRefreshing, setIsRefreshing] = useState(false);
  const [selectedAlert, setSelectedAlert] = useState<Alert | null>(null);
  const [showAnalysisModal, setShowAnalysisModal] = useState(false);
  const wsRef = useRef<WebSocket | null>(null);
  const reconnectTimeoutRef = useRef<NodeJS.Timeout | null>(null);
  const reconnectAttemptsRef = useRef(0);
  const maxReconnectAttempts = 5;

  const backendUrl = import.meta.env.VITE_BACKEND_URL || 'http://localhost:3001';
  const { analysis, loading, error, cached, refetch } = useAIAnalysis(
    selectedAlert?.id || '',
    backendUrl
  );

  const handleAnalyzeAlert = (alert: Alert) => {
    setSelectedAlert(alert);
    setShowAnalysisModal(true);
  };

  // Trigger analysis when modal opens with selected alert
  useEffect(() => {
    if (showAnalysisModal && selectedAlert && refetch) {
      refetch();
    }
  }, [showAnalysisModal, selectedAlert, refetch]);

  // Connect to WebSocket
  const connectWebSocket = () => {
    try {
      const wsUrl = BACKEND_URL.startsWith('http') 
        ? BACKEND_URL.replace(/^http/, 'ws')
        : BACKEND_URL;
      
      console.log('Connecting to WebSocket:', wsUrl);
      const ws = new WebSocket(wsUrl);

      ws.onopen = () => {
        console.log('✓ WebSocket connected');
        setIsConnected(true);
        reconnectAttemptsRef.current = 0;
      };

      ws.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);

          if (data.type === 'initial-data') {
            // Initial data load
            console.log(`Loaded ${data.alerts.length} initial alerts`);
            setAlerts(data.alerts);
          } else if (data.type === 'alerts-update') {
            // Real-time update - add new alerts to the front
            console.log(`Received ${data.alerts.length} new alerts`);
            setAlerts((prev) => {
              const updated = [...data.alerts, ...prev].slice(0, MAX_ALERTS);
              return updated;
            });
          }
        } catch (error) {
          console.error('Error parsing WebSocket message:', error);
        }
      };

      ws.onerror = (error) => {
        console.error('✗ WebSocket error:', error);
        setIsConnected(false);
      };

      ws.onclose = () => {
        console.log('✗ WebSocket disconnected');
        setIsConnected(false);

        // Attempt to reconnect with exponential backoff
        if (reconnectAttemptsRef.current < maxReconnectAttempts) {
          const delay = Math.min(1000 * Math.pow(2, reconnectAttemptsRef.current), 10000);
          console.log(`Reconnecting in ${delay}ms... (attempt ${reconnectAttemptsRef.current + 1})`);
          reconnectTimeoutRef.current = setTimeout(() => {
            reconnectAttemptsRef.current++;
            connectWebSocket();
          }, delay);
        } else {
          console.error('Max reconnection attempts reached');
        }
      };

      wsRef.current = ws;
    } catch (error) {
      console.error('Error creating WebSocket connection:', error);
    }
  };

  // Fallback: Fetch alerts via REST API
  const fetchAlertsViaAPI = async () => {
    try {
      const baseUrl = BACKEND_URL.replace(/^ws/, 'http');
      const response = await fetch(`${baseUrl}/api/alerts`);
      if (response.ok) {
        const data = await response.json();
        setAlerts(data.alerts);
        setIsConnected(true);
      }
    } catch (error) {
      console.error('Error fetching alerts via API:', error);
    }
  };

  // Refresh alerts manually
  const refreshAlerts = async () => {
    setIsRefreshing(true);
    try {
      const baseUrl = BACKEND_URL.replace(/^ws/, 'http');
      const response = await fetch(`${baseUrl}/api/alerts/refresh`, { method: 'POST' });
      if (response.ok) {
        console.log('Alerts refreshed');
        // Re-fetch alerts after refresh
        await fetchAlertsViaAPI();
      }
    } catch (error) {
      console.error('Error refreshing alerts:', error);
    } finally {
      setIsRefreshing(false);
    }
  };

  useEffect(() => {
    // Try WebSocket first
    connectWebSocket();

    // Fallback to REST API if WebSocket fails to connect after 5 seconds
    const apiFallbackTimeout = setTimeout(() => {
      if (!isConnected) {
        console.log('WebSocket connection timeout, falling back to REST API polling...');
        fetchAlertsViaAPI();
        
        // Poll API every 2 seconds
        const pollInterval = setInterval(() => {
          fetchAlertsViaAPI();
        }, 2000);

        return () => clearInterval(pollInterval);
      }
    }, 5000);

    return () => {
      clearTimeout(apiFallbackTimeout);
      if (reconnectTimeoutRef.current) {
        clearTimeout(reconnectTimeoutRef.current);
      }
      if (wsRef.current) {
        wsRef.current.close();
      }
    };
  }, []);

  const filteredAlerts = alerts.filter((alert) => {
    // Source filter
    if (sourceFilter !== 'ALL' && alert.source !== sourceFilter) {
      return false;
    }

    // Confidence filter
    if (confidenceFilter === 'HIGH' && alert.confidence <= 0.95) return false;
    if (confidenceFilter === 'MEDIUM' && (alert.confidence < 0.8 || alert.confidence > 0.95)) return false;
    if (confidenceFilter === 'LOW' && alert.confidence >= 0.8) return false;

    // Search filter
    if (searchQuery) {
      const query = searchQuery.toLowerCase();
      return (
        alert.src_ip.includes(query) ||
        alert.dst_ip.includes(query) ||
        alert.proto.toLowerCase().includes(query) ||
        alert.type.toLowerCase().includes(query)
      );
    }

    return true;
  });

  return (
    <div className="min-h-screen bg-background">
      {/* Header */}
      <header className="border-b-2 border-primary bg-card shadow-lg">
        <div className="container mx-auto px-4 py-6">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <Shield className="w-8 h-8 text-primary" />
              <div>
                <h1 className="text-2xl font-bold font-mono text-foreground tracking-wider">
                  CYBERWATCH
                </h1>
                <p className="text-sm text-muted-foreground font-mono">Real-Time Threat Detection</p>
              </div>
            </div>
            <div className="flex items-center gap-4">
              <button
                onClick={refreshAlerts}
                disabled={isRefreshing}
                className="p-2 rounded-lg hover:bg-card/50 transition-colors disabled:opacity-50"
                title="Refresh alerts"
              >
                <RefreshCw className={`w-5 h-5 text-primary ${isRefreshing ? 'animate-spin' : ''}`} />
              </button>
              <ConnectionStatus isConnected={isConnected} />
            </div>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="container mx-auto px-4 py-8">
        <div className="space-y-6">
          {/* Stats Bar */}
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            <div className="bg-card border-2 border-border rounded-lg p-4">
              <p className="text-sm font-mono text-muted-foreground">TOTAL ALERTS</p>
              <p className="text-3xl font-bold font-mono text-foreground">{alerts.length}</p>
            </div>
            <div className="bg-card border-2 border-alert-high rounded-lg p-4">
              <p className="text-sm font-mono text-muted-foreground">HIGH SEVERITY</p>
              <p className="text-3xl font-bold font-mono text-alert-high">
                {alerts.filter((a) => a.confidence > 0.95).length}
              </p>
            </div>
            <div className="bg-card border-2 border-alert-medium rounded-lg p-4">
              <p className="text-sm font-mono text-muted-foreground">MEDIUM SEVERITY</p>
              <p className="text-3xl font-bold font-mono text-alert-medium">
                {alerts.filter((a) => a.confidence >= 0.8 && a.confidence <= 0.95).length}
              </p>
            </div>
            <div className="bg-card border-2 border-alert-low rounded-lg p-4">
              <p className="text-sm font-mono text-muted-foreground">LOW SEVERITY</p>
              <p className="text-3xl font-bold font-mono text-alert-low">
                {alerts.filter((a) => a.confidence < 0.8).length}
              </p>
            </div>
          </div>

          {/* Graphs Panel */}
          <GraphsPanel alerts={alerts} ws={wsRef.current} />

          {/* Filter Bar */}
          <div className="bg-card border-2 border-border rounded-lg p-4">
            <FilterBar
              sourceFilter={sourceFilter}
              setSourceFilter={setSourceFilter}
              confidenceFilter={confidenceFilter}
              setConfidenceFilter={setConfidenceLevel}
              searchQuery={searchQuery}
              setSearchQuery={setSearchQuery}
            />
          </div>

          {/* Alerts List */}
          <div className="space-y-3">
            {filteredAlerts.length === 0 ? (
              <div className="bg-card border-2 border-border rounded-lg p-12 text-center">
                <p className="text-muted-foreground font-mono">No alerts match your filters</p>
              </div>
            ) : (
              filteredAlerts.map((alert) => (
                <AlertCard 
                  alert={alert} 
                  key={alert.id}
                  onAnalyze={handleAnalyzeAlert}
                />
              ))
            )}
          </div>
        </div>
      </main>

      {/* AI Analysis Modal */}
      {selectedAlert && (
        <AIAnalysisModal
          isOpen={showAnalysisModal}
          alertType={selectedAlert.type}
          analysis={analysis}
          loading={loading}
          error={error}
          cached={cached}
          onClose={() => {
            setShowAnalysisModal(false);
            setSelectedAlert(null);
          }}
        />
      )}
    </div>
  );
};

export default Index;
