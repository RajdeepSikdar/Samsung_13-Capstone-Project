import { Alert } from '@/types/alert';
import { Card } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Shield, Server, Activity } from 'lucide-react';

interface AlertCardProps {
  alert: Alert;
  onAnalyze?: (alert: Alert) => void;
}

const getConfidenceColor = (confidence: number) => {
  if (confidence > 0.95) return 'border-alert-high bg-alert-high/10';
  if (confidence >= 0.8) return 'border-alert-medium bg-alert-medium/10';
  return 'border-alert-low bg-alert-low/10';
};

const getConfidenceBadge = (confidence: number) => {
  if (confidence > 0.95) return 'HIGH';
  if (confidence >= 0.8) return 'MEDIUM';
  return 'LOW';
};

export const AlertCard = ({ alert, onAnalyze }: AlertCardProps) => {
  const formattedTime = new Date(alert.timestamp).toLocaleString('en-US', {
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
  });

  return (
    <Card
      className={`border-2 ${getConfidenceColor(alert.confidence)} animate-fade-in transition-all hover:shadow-lg hover:scale-[1.01]`}
    >
      <div className="p-4 space-y-3">
        <div className="flex items-start justify-between">
          <div className="flex items-center gap-2">
            {alert.source === 'NIDS' ? (
              <Activity className="w-5 h-5 text-cyber-glow" />
            ) : (
              <Server className="w-5 h-5 text-cyber-glow" />
            )}
            <div>
              <h3 className="font-mono font-bold text-foreground">{alert.type}</h3>
              <p className="text-xs font-mono text-muted-foreground">{formattedTime}</p>
            </div>
          </div>
          <div className="flex gap-2">
            <Badge variant="outline" className="font-mono border-primary text-primary">
              {alert.source}
            </Badge>
            <Badge
              variant="outline"
              className={`font-mono ${
                alert.confidence > 0.95
                  ? 'border-alert-high text-alert-high'
                  : alert.confidence >= 0.8
                  ? 'border-alert-medium text-alert-medium'
                  : 'border-alert-low text-alert-low'
              }`}
            >
              {getConfidenceBadge(alert.confidence)}
            </Badge>
          </div>
        </div>

        <div className="grid grid-cols-2 md:grid-cols-4 gap-3 text-sm font-mono">
          <div>
            <p className="text-muted-foreground text-xs">SOURCE IP</p>
            <p className="text-foreground font-semibold">{alert.src_ip}</p>
          </div>
          <div>
            <p className="text-muted-foreground text-xs">DEST IP</p>
            <p className="text-foreground font-semibold">{alert.dst_ip}</p>
          </div>
          <div>
            <p className="text-muted-foreground text-xs">PROTOCOL</p>
            <p className="text-foreground font-semibold">{alert.proto}</p>
          </div>
          <div>
            <p className="text-muted-foreground text-xs">CONFIDENCE</p>
            <p className="text-foreground font-semibold">{(alert.confidence * 100).toFixed(1)}%</p>
          </div>
        </div>

        {alert.details && (
          <div className="pt-2 border-t border-border">
            <p className="text-sm font-mono text-muted-foreground">{alert.details}</p>
          </div>
        )}

        {onAnalyze && (
          <div className="pt-2 border-t border-border flex justify-end">
            <button
              onClick={() => onAnalyze(alert)}
              className="px-3 py-1 text-xs font-mono bg-primary/10 hover:bg-primary/20 border border-primary rounded text-primary transition-colors"
              title="Get AI analysis for this alert"
            >
              More Info 👆🏼
            </button>
          </div>
        )}
      </div>
    </Card>
  );
};
