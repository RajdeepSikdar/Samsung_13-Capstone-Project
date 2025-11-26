export interface Alert {
  id: string;
  timestamp: string;
  source: 'NIDS' | 'HIDS';
  type: string;
  confidence: number;
  src_ip: string;
  dst_ip: string;
  proto: string;
  details?: string;
}

export type AlertSource = 'NIDS' | 'HIDS' | 'ALL';
export type ConfidenceLevel = 'ALL' | 'HIGH' | 'MEDIUM' | 'LOW';
