import { Input } from '@/components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Search } from 'lucide-react';
import { AlertSource, ConfidenceLevel } from '@/types/alert';

interface FilterBarProps {
  sourceFilter: AlertSource;
  setSourceFilter: (source: AlertSource) => void;
  confidenceFilter: ConfidenceLevel;
  setConfidenceFilter: (level: ConfidenceLevel) => void;
  searchQuery: string;
  setSearchQuery: (query: string) => void;
}

export const FilterBar = ({
  sourceFilter,
  setSourceFilter,
  confidenceFilter,
  setConfidenceFilter,
  searchQuery,
  setSearchQuery,
}: FilterBarProps) => {
  return (
    <div className="flex flex-col md:flex-row gap-4 items-center">
      <div className="relative flex-1 w-full">
        <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 text-muted-foreground w-4 h-4" />
        <Input
          placeholder="Search by IP or protocol..."
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
          className="pl-10 font-mono bg-secondary border-border focus:border-primary"
        />
      </div>

      <Select value={sourceFilter} onValueChange={(value) => setSourceFilter(value as AlertSource)}>
        <SelectTrigger className="w-full md:w-40 font-mono bg-secondary border-border">
          <SelectValue placeholder="Source" />
        </SelectTrigger>
        <SelectContent>
          <SelectItem value="ALL">All Sources</SelectItem>
          <SelectItem value="NIDS">NIDS Only</SelectItem>
          <SelectItem value="HIDS">HIDS Only</SelectItem>
        </SelectContent>
      </Select>

      <Select
        value={confidenceFilter}
        onValueChange={(value) => setConfidenceFilter(value as ConfidenceLevel)}
      >
        <SelectTrigger className="w-full md:w-40 font-mono bg-secondary border-border">
          <SelectValue placeholder="Confidence" />
        </SelectTrigger>
        <SelectContent>
          <SelectItem value="ALL">All Levels</SelectItem>
          <SelectItem value="HIGH">High (&gt;95%)</SelectItem>
          <SelectItem value="MEDIUM">Medium (80-95%)</SelectItem>
          <SelectItem value="LOW">Low (&lt;80%)</SelectItem>
        </SelectContent>
      </Select>
    </div>
  );
};
