import React from 'react';
import { usePortal } from '../../context/PortalContext';

export default function MedicalId() {
  const { digitalId } = usePortal();

  return (<section className="panel medical-id">
    <h2>Digital medical ID</h2>
    <p>This synthetic QR code contains only the identifier, not medical details.</p>{digitalId && <>
    <img src={digitalId.qr_png_data_url} alt="QR code for synthetic medical ID" />
    <strong>{digitalId.medical_id}</strong>
    </>}</section>);
}
