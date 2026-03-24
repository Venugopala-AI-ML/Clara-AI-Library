import { useEffect, useState } from 'react';
import { AuthenticatedTemplate, UnauthenticatedTemplate, useMsal } from '@azure/msal-react';
import { loginRequest } from './authConfig';
import { createBrowserRouter, RouterProvider, Navigate } from 'react-router-dom';
import Layout from './components/Layout/Layout';
import RunsPanel from './components/ProjectPage/RunsPanel';
import VerificationStation from './components/VerificationStation/VerificationStation';
import RunStatus from './models/RunStatus';
import webSocketService from './socket';
import fetchRuns from './functions/fetchRuns';
import ErrorBoundary from './components/ErrorBoundary';
import { NotificationProvider } from './components/Common/Notifications/NotificationProvider';
import { SelectionProvider } from './components/VerificationStation/SelectionContext';
import { DocumentDataProvider } from './components/VerificationStation/DocumentDataContext';
import { RunsDataProvider } from './components/ProjectPage/RunsDataContext';

export default function App(): JSX.Element {
  const [runStatus, setRunStatus] = useState<RunStatus | null>(null);
  const [documentProgressPercent, setDocumentProgressPercent] = useState<number>(0);
  const { instance: msalInstance } = useMsal();
  const messageStream$ = webSocketService.getProcessingStatusSubject();

  useEffect(() => {
    const subscription = messageStream$.subscribe({
      next: val => {
        if (val.status) setRunStatus(val.status);
        if (val.document_processing_status_percent) {
          setDocumentProgressPercent(
            val.document_processing_status_percent.document_processing_status_percent,
          );
        }
      },
    });
    return () => {
      subscription.unsubscribe();
    };
  }, []);

  const router = createBrowserRouter([
    {
      path: '/',
      element: <Navigate to="/Projects" replace={true} />,
    },
    {
      path: 'callback',
      element: <Navigate to="/Projects" replace={true} />,
    },
    {
      path: 'Projects',
      element: <Layout />,
      children: [
        {
          index: true,
          element: (
            <RunsDataProvider>
              <RunsPanel runStatus={runStatus} />
            </RunsDataProvider>
          ),
        },
        {
          path: ':ProjectID/:ProjectName',
          element: (
            <RunsDataProvider>
              <RunsPanel runStatus={runStatus} />
            </RunsDataProvider>
          ),
          loader: async ({ params }) => {
            const runs = await fetchRuns(params.ProjectID);
            return runs;
          },
          errorElement: <ErrorBoundary />,
        },
      ],
    },
    {
      path: 'VerificationStation/:ProjectID/:ProjectName/:runID/:runName',
      element: <Layout />,
      children: [
        {
          index: true,
          element: (
            <SelectionProvider>
              <DocumentDataProvider>
                <VerificationStation
                  documentProgress={documentProgressPercent}
                  runStatus={runStatus}
                />
              </DocumentDataProvider>
            </SelectionProvider>
          ),
          errorElement: <ErrorBoundary />,
        },
      ],
    },
  ]);

  const handleRedirect = () => {
    msalInstance.loginRedirect({ ...loginRequest, prompt: 'select_account' }).catch(console.error);
  };

  return (
    <NotificationProvider>
      <AuthenticatedTemplate>
        <RouterProvider router={router} />
      </AuthenticatedTemplate>
      <UnauthenticatedTemplate>
        <div>
          <h2>You need to log in to access the app.</h2>
          <button onClick={handleRedirect}>Login</button>
        </div>
      </UnauthenticatedTemplate>
    </NotificationProvider>
  );
}
