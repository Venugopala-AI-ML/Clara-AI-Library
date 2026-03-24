import CoordinateData from '@/models/CoordinateData';
import { ElementData, TableElement } from '@/models/RdeData';
import Document from '@/models/DocumentData';
import React, { createContext, useContext, useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import DocumentTypeData from '@/models/DocumentTypeData';
import FullRunData from '@/models/FullRunData';
import fetchRun from '@/functions/fetchRun';
import { useNotification } from '@/components/Common/Notifications/NotificationProvider';

interface ContextProps {
  documentTypes: DocumentTypeData[] | null;
  setDocumentTypes: React.Dispatch<React.SetStateAction<DocumentTypeData[] | null>>;
  documents: Document[];
  setDocuments: React.Dispatch<React.SetStateAction<Document[]>>;
  documentRdes: Record<string, ElementData>;
  setDocumentRdes: React.Dispatch<React.SetStateAction<Record<string, ElementData>>>;
  tables: TableElement[];
  setTables: React.Dispatch<React.SetStateAction<TableElement[]>>;
  documentCoordinates: CoordinateData[];
  setDocumentCoordinates: React.Dispatch<React.SetStateAction<CoordinateData[]>>;
  loadedRun: FullRunData | null;
  isNewRdesLoaded: boolean;
  setIsNewRdesLoaded: React.Dispatch<React.SetStateAction<boolean>>;
}

const DocumentDataContext = createContext<ContextProps | undefined>(undefined);

export const useDocumentDataContext = (): ContextProps => {
  const context = useContext(DocumentDataContext);
  if (!context) {
    throw new Error('Must use DocumentDataContext within Document Data Provider');
  }
  return context;
};
export const DocumentDataProvider = ({ children }: { children: React.ReactNode }): JSX.Element => {
  // const loadedRun = useLoaderData() as FullRunData;
  const { ProjectID, runID } = useParams();
  const { addNotification } = useNotification();
  const [loadedRun, setLoadedRun] = useState<FullRunData | null>(null);
  const [documentTypes, setDocumentTypes] = useState<DocumentTypeData[] | null>(null);
  const [documents, setDocuments] = useState<Document[]>([]);
  const [documentRdes, setDocumentRdes] = useState<Record<string, ElementData>>({});
  const [tables, setTables] = useState<any>([]);
  const [documentCoordinates, setDocumentCoordinates] = useState<CoordinateData[]>([]);
  const [isNewRdesLoaded, setIsNewRdesLoaded] = useState<boolean>(false);

  useEffect(() => {
    (async () => {
      try {
        const run = await fetchRun(ProjectID, runID);
        setLoadedRun(run);
        setDocuments(run.documents);
        setDocumentTypes(run.selected_document_types);
      } catch (error: any) {
        console.error('Error fetching run information:', error);
        const errorMessage =
          error.message || 'An error occurred while fetching the run information.';
        addNotification({
          title: 'Error',
          message: errorMessage,
          type: 'danger',
          sticky: true,
        });
      }
    })();
  }, [ProjectID, runID]);

  return (
    <DocumentDataContext.Provider
      value={{
        documentTypes,
        setDocumentTypes,
        documents,
        setDocuments,
        documentRdes,
        setDocumentRdes,
        tables,
        setTables,
        documentCoordinates,
        setDocumentCoordinates,
        loadedRun,
        isNewRdesLoaded,
        setIsNewRdesLoaded,
      }}>
      {children}
    </DocumentDataContext.Provider>
  );
};
