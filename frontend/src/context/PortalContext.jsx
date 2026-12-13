import React, { createContext, useContext, useEffect, useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { request } from '../services/api';
import { useAuth } from './AuthContext';

const PortalContext = createContext(null);
const recordTypes = ['documents', 'vitals', 'summaries', 'encounters', 'prescriptions'];

export function PortalProvider({ children }) {
  const { user, token } = useAuth();
  const isDoctor = user.role === 'doctor';
  const clinical = isDoctor || user.role === 'patient';
  const navigate = useNavigate();
  const [selection, setPatientId] = useState('');
  const [patients, setPatients] = useState([]);
  const patientId = isDoctor ? (patients.some(item => item.id === selection) ? selection : patients[0]?.id || '') : clinical ? user.id : "";
  const [workspace, setWorkspace] = useState({ appointments: [], doctors: [] });
  const [record, setRecord] = useState(null);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [busy, setBusy] = useState(false);
  const call = useMemo(() => (path, options) => request(path, token, options), [token]);
  const post = (path, body) => call(path, { method: 'POST', body: JSON.stringify(body) });

  async function loadRecord(id) {
    const values = await Promise.all(recordTypes.map(name => call('/patients/' + id + '/' + name)));
    return { id, ...Object.fromEntries(recordTypes.map((name, index) => [name, values[index]])) };
  }

  useEffect(() => {
    if (!clinical) return;
    let active = true;
    const endpoints = { appointments: '/appointments', doctors: '/doctors',
      ...(isDoctor ? { patients: '/patients' } : { digitalId: '/me/digital-id' }) };
    Object.entries(endpoints).forEach(([key, url]) => {
      call(url).then(value => {
        if (!active) return;
        if (key === 'patients') setPatients(value);
        else setWorkspace(previous => ({ ...previous, [key]: value }));
      }).catch(exception => { if (active) setError(exception.message); });
    });
    return () => { active = false; };
  }, [call, isDoctor, clinical]);

  useEffect(() => {
    if (!patientId) return;
    let active = true;
    loadRecord(patientId).then(value => {
      if (active) setRecord(value);
    }).catch(exception => { if (active) setError(exception.message); });
    return () => { active = false; };
  }, [patientId, call]);

  async function reloadPatients() {
    if (isDoctor) setPatients(await call('/patients'));
  }

  async function refresh() {
    const appointments = await call('/appointments');
    setWorkspace(previous => ({ ...previous, appointments }));
    await reloadPatients();
    if (patientId) setRecord(await loadRecord(patientId));
  }

  async function run(task, success) {
    setBusy(true);
    setError('');
    setNotice('');
    try { await task(); if (success) setNotice(success); }
    catch (exception) { setError(exception.message); }
    finally { setBusy(false); }
  }

  const records = Object.fromEntries(recordTypes.map(name => [name, record?.id === patientId ? record[name] : []]));
  const value = { user, isDoctor, patientId, patients, setPatientId, ...workspace, ...records,
    run, call, post, refresh, reloadPatients, error, notice, busy, setTab: tab => navigate('/' + tab) };
  return <PortalContext.Provider value={value}>{children}</PortalContext.Provider>;
}

export const usePortal = () => useContext(PortalContext);
