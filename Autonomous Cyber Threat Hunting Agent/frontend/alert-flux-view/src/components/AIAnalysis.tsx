import { Sparkles, Copy, CheckCircle2, AlertCircle } from 'lucide-react';
import { useState } from 'react';

interface AIInsightsButtonProps {
  onClick: () => void;
  loading?: boolean;
  disabled?: boolean;
}

// Simple markdown parser for formatting
const parseMarkdown = (text: string) => {
  const lines = text.split('\n');
  const elements: JSX.Element[] = [];

  lines.forEach((line, idx) => {
    // Headers (##, ###, etc.)
    if (line.startsWith('## ')) {
      elements.push(
        <h3 key={idx} className="text-lg font-bold text-primary mt-3 mb-2">
          {line.replace(/^## /, '')}
        </h3>
      );
    } else if (line.startsWith('### ')) {
      elements.push(
        <h4 key={idx} className="text-base font-semibold text-primary mt-2 mb-1">
          {line.replace(/^### /, '')}
        </h4>
      );
    }
    // Bold text (**text**)
    else if (line.includes('**')) {
      const parts = line.split(/(\*\*.*?\*\*)/);
      elements.push(
        <p key={idx} className="text-sm leading-relaxed">
          {parts.map((part, i) => 
            part.startsWith('**') && part.endsWith('**') ? (
              <strong key={i} className="font-bold text-foreground">
                {part.replace(/\*\*/g, '')}
              </strong>
            ) : (
              <span key={i}>{part}</span>
            )
          )}
        </p>
      );
    }
    // Bullet points (* or - )
    else if (line.match(/^\s*[-*]\s+/)) {
      const content = line.replace(/^\s*[-*]\s+/, '');
      elements.push(
        <li key={idx} className="text-sm ml-4 leading-relaxed">
          {content.includes('**') ? (
            <>
              {content.split(/(\*\*.*?\*\*)/).map((part, i) =>
                part.startsWith('**') && part.endsWith('**') ? (
                  <strong key={i} className="font-bold">
                    {part.replace(/\*\*/g, '')}
                  </strong>
                ) : (
                  <span key={i}>{part}</span>
                )
              )}
            </>
          ) : (
            content
          )}
        </li>
      );
    }
    // Empty lines
    else if (line.trim() === '') {
      elements.push(<div key={idx} className="h-2" />);
    }
    // Regular paragraphs
    else if (line.trim()) {
      elements.push(
        <p key={idx} className="text-sm leading-relaxed">
          {line.includes('**') ? (
            <>
              {line.split(/(\*\*.*?\*\*)/).map((part, i) =>
                part.startsWith('**') && part.endsWith('**') ? (
                  <strong key={i} className="font-bold">
                    {part.replace(/\*\*/g, '')}
                  </strong>
                ) : (
                  <span key={i}>{part}</span>
                )
              )}
            </>
          ) : (
            line
          )}
        </p>
      );
    }
  });

  return elements;
};

export const AIInsightsButton = ({ onClick, loading = false, disabled = false }: AIInsightsButtonProps) => {
  return (
    <button
      onClick={onClick}
      disabled={disabled || loading}
      className="px-3 py-1 text-xs font-mono bg-primary/10 hover:bg-primary/20 border border-primary rounded text-primary transition-colors disabled:opacity-50 flex items-center gap-2"
      title="Get AI analysis"
    >
      <Sparkles className={`w-3 h-3 ${loading ? 'animate-spin' : ''}`} />
      {loading ? 'Analyzing...' : 'AI Insights'}
    </button>
  );
};

interface AIAnalysisModalProps {
  isOpen: boolean;
  onClose: () => void;
  analysis: string | null;
  loading: boolean;
  error: string | null;
  cached: boolean;
  alertType: string;
}

export const AIAnalysisModal = ({
  isOpen,
  onClose,
  analysis,
  loading,
  error,
  cached,
  alertType,
}: AIAnalysisModalProps) => {
  const [copied, setCopied] = useState(false);

  if (!isOpen) return null;

  const handleCopy = () => {
    if (analysis) {
      navigator.clipboard.writeText(analysis);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  };

  return (
    <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
      <div className="bg-card border-2 border-primary rounded-lg max-w-2xl w-full max-h-[80vh] overflow-auto">
        {/* Header */}
        <div className="sticky top-0 border-b-2 border-border bg-card p-4 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Sparkles className="w-5 h-5 text-primary" />
            <h2 className="text-lg font-mono font-bold">AI Security Analysis</h2>
            <span className="text-xs font-mono text-muted-foreground">{alertType}</span>
          </div>
          <button
            onClick={onClose}
            className="text-muted-foreground hover:text-foreground transition-colors"
            title="Close modal"
          >
            ✕
          </button>
        </div>

        {/* Content */}
        <div className="p-6 space-y-4">
          {/* Loading State */}
          {loading && (
            <div className="flex items-center justify-center py-8">
              <div className="animate-spin">
                <Sparkles className="w-8 h-8 text-primary" />
              </div>
              <span className="ml-3 font-mono text-sm">Analyzing...</span>
            </div>
          )}

          {/* Error State */}
          {error && !loading && (
            <div className="bg-alert-high/10 border-2 border-alert-high rounded-lg p-4 flex gap-3">
              <AlertCircle className="w-5 h-5 text-alert-high flex-shrink-0" />
              <div>
                <p className="font-mono font-bold text-alert-high">Analysis Failed</p>
                <p className="text-sm text-muted-foreground font-mono">{error}</p>
              </div>
            </div>
          )}

          {/* Success State */}
          {analysis && !loading && !error && (
            <>
              {cached && (
                <div className="bg-alert-medium/10 border-2 border-alert-medium rounded-lg p-2">
                  <p className="text-xs font-mono text-alert-medium">📦 Cached Result</p>
                </div>
              )}

              <div className="bg-background rounded-lg p-4 border border-border space-y-3 text-foreground">
                {parseMarkdown(analysis)}
              </div>

              {/* Actions */}
              <div className="flex gap-2 justify-end">
                <button
                  onClick={handleCopy}
                  className="px-3 py-1 text-xs font-mono bg-primary/10 hover:bg-primary/20 border border-primary rounded text-primary transition-colors flex items-center gap-2"
                >
                  {copied ? (
                    <>
                      <CheckCircle2 className="w-4 h-4" />
                      Copied!
                    </>
                  ) : (
                    <>
                      <Copy className="w-4 h-4" />
                      Copy
                    </>
                  )}
                </button>
              </div>
            </>
          )}
        </div>

        {/* Footer */}
        <div className="border-t-2 border-border bg-card p-4 flex justify-end gap-2">
          <button 
            onClick={onClose} 
            className="px-3 py-1 text-xs font-mono bg-card hover:bg-card/80 border border-border rounded text-foreground transition-colors"
          >
            Close
          </button>
        </div>
      </div>
    </div>
  );
};
