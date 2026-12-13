import React from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AuthProvider, useAuth } from './context/AuthContext';
import { PortalProvider } from './context/PortalContext';
import ProtectedRoute from './routes/ProtectedRoute';
import PortalLayout from './layouts/PortalLayout';
import Login from './pages/auth/Login';
import Registration from './pages/auth/Registration';
import PatientDashboard from './pages/patient/Dashboard';
import DoctorDashboard from './pages/doctor/Dashboard';
import Documents from './pages/patient/Documents';
import MedicalId from './pages/patient/MedicalId';
import MedicalHistory from './pages/patient/MedicalHistory';
import Vitals from './pages/patient/Vitals';
import Appointments from './pages/patient/Appointments';
import Evidence from './pages/doctor/Evidence';
import Evaluation from './pages/research/Evaluation';
import { ResearchDashboard, Requirements, RequirementForm, Submissions, Datasets, Compensation, Profile } from './pages/research/Marketplace';
import Opportunities from './pages/patient/Opportunities';

function Workspace() {
  const { user } = useAuth();
  return <PortalProvider key={user.id}><PortalLayout /></PortalProvider>;
}

function Overview() {
  const { user } = useAuth();
  if (user.role === 'doctor') return <DoctorDashboard />;
  if (user.role === 'patient') return <PatientDashboard />;
  return <ResearchDashboard />;
}

export default function App() {
  return <BrowserRouter><AuthProvider><Routes>
    <Route path="/login" element={<Login />} />
    <Route path="/register" element={<Registration />} />
    <Route element={<ProtectedRoute />}>
      <Route element={<Workspace />}>
        <Route index element={<Navigate to="/overview" replace />} />
        <Route path="overview" element={<Overview />} />
        <Route element={<ProtectedRoute role={['patient', 'doctor']} />}>
          <Route path="documents" element={<Documents />} />
          <Route path="history" element={<MedicalHistory />} />
          <Route path="insights" element={<Evidence />} />
          <Route path="vitals" element={<Vitals />} />
          <Route path="appointments" element={<Appointments />} />
        </Route>
        <Route element={<ProtectedRoute role="patient" />}>
          <Route path="medical-id" element={<MedicalId />} />
          <Route path="opportunities" element={<Opportunities />} />
          <Route path="my-submissions" element={<Submissions />} />
        </Route>
        <Route element={<ProtectedRoute role={['doctor', 'researcher']} />}>
          <Route path="research" element={<Evaluation />} />
        </Route>
        <Route element={<ProtectedRoute role={['researcher', 'reviewer']} />}>
          <Route path="requirements" element={<Requirements />} />
          <Route path="submissions" element={<Submissions />} />
        </Route>
        <Route element={<ProtectedRoute role="researcher" />}>
          <Route path="requirements/new" element={<RequirementForm />} />
          <Route path="requirements/:id/edit" element={<RequirementForm />} />
          <Route path="datasets" element={<Datasets />} />
          <Route path="compensation" element={<Compensation />} />
          <Route path="profile" element={<Profile />} />
        </Route>
      </Route>
    </Route>
    <Route path="*" element={<Navigate to="/" replace />} />
  </Routes></AuthProvider></BrowserRouter>;
}
