import { Alert } from '@/types/alert';

const alertTypes = [
  'Network Anomaly',
  'Port Scan Detected',
  'Suspicious Traffic',
  'Host Anomaly',
  'Unauthorized Access Attempt',
  'Malware Signature Match',
  'DDoS Attack Pattern',
  'SQL Injection Attempt',
  'Brute Force Attack',
  'Data Exfiltration',
];

const generateRandomIP = () => {
  return `${Math.floor(Math.random() * 255)}.${Math.floor(Math.random() * 255)}.${Math.floor(Math.random() * 255)}.${Math.floor(Math.random() * 255)}`;
};

const protocols = ['TCP', 'UDP', 'ICMP', 'HTTP', 'HTTPS', 'SSH', 'FTP'];

const details = [
  'Multiple failed login attempts detected',
  'Unusual outbound traffic pattern',
  'Known malicious IP address detected',
  'Abnormal packet size distribution',
  'Signature matches CVE-2023-1234',
  'Encrypted traffic to suspicious domain',
  'Privilege escalation attempt detected',
  'Unauthorized file access',
];

export const generateMockAlert = (): Alert => {
  const source = Math.random() > 0.5 ? 'NIDS' : 'HIDS';
  const confidence = Math.random();
  
  return {
    id: `alert-${Date.now()}-${Math.random().toString(36).substr(2, 9)}`,
    timestamp: new Date().toISOString(),
    source,
    type: alertTypes[Math.floor(Math.random() * alertTypes.length)],
    confidence: parseFloat(confidence.toFixed(3)),
    src_ip: generateRandomIP(),
    dst_ip: generateRandomIP(),
    proto: protocols[Math.floor(Math.random() * protocols.length)],
    details: Math.random() > 0.3 ? details[Math.floor(Math.random() * details.length)] : undefined,
  };
};
