import React from 'react';
import { FileText } from 'lucide-react';

export default function Citations({ citations }) {
  return citations.map((citation, index) => <div className="citation" key={citation.chunk_id}>
    <FileText size={16} /> [{index + 1}] {citation.filename}, page {citation.page}
  </div>);
}
