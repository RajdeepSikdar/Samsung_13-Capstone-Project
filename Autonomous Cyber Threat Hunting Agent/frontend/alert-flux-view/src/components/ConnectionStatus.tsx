interface ConnectionStatusProps {
  isConnected: boolean;
}

export const ConnectionStatus = ({ isConnected }: ConnectionStatusProps) => {
  return (
    <div className="flex items-center gap-2">
      <div
        className={`w-3 h-3 rounded-full ${
          isConnected ? 'bg-cyber-green animate-pulse-glow' : 'bg-muted'
        }`}
      />
      <span className="text-sm font-mono text-foreground">
        {isConnected ? 'LIVE' : 'DISCONNECTED'}
      </span>
    </div>
  );
};
