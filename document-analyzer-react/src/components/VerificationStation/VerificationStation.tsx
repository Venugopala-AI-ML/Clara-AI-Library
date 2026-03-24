import { useEffect, useState } from 'react';
import { Accordion } from '@/shared/Accordion/Accordion';
import FileViewer from '../FileViewer/FileViewer';
import DocLevelTable from '../RDEList/DocLevelTable';
import RDEListAccordion from '../RDEList/RDEListAccordion';
import styles from './VerificationStation.module.css';
import DocumentManager from '../DocumentManager/DocumentManager';
import { HighlightModeProvider } from './HighLightModeContext';
import Dragger from '../Dragger';
import TablesContainer from '../RDEList/TablesContainer';
import OutputButton from './OutputButton';
import fetchRDEs from '@/functions/fetchRdes';
import { ExtractedRdes } from '@/models/RdeData';
import { useDocumentDataContext } from '@/components/VerificationStation/DocumentDataContext';
import CoordinateData from '@/models/CoordinateData';
import { useSelectionContext } from '@/components/VerificationStation/SelectionContext';
import { useNotification } from '@/components/Common/Notifications/NotificationProvider';
import { useParams } from 'react-router-dom';

interface VerificationStationProps {
  documentProgress: any;
  runStatus: any;
}

const VerificationStation: React.FC<VerificationStationProps> = ({
  documentProgress,
  runStatus,
}) => {
  const [leftWidth, setLeftWidth] = useState<number>(700);
  const [documentVerification] = useState<boolean>(false);

  const {
    activeDocumentName,
    activeTable,
    selectedDocumentId,
    setSelectedDocumentProcessingStatus,
    selectedDocumentProcessingStatus,
  } = useSelectionContext();
  const { setDocuments, setDocumentRdes, setTables, setDocumentCoordinates, setIsNewRdesLoaded } =
    useDocumentDataContext();
  const { addNotification } = useNotification();
  const { ProjectID, runID } = useParams();

  useEffect(() => {
    if (!runStatus) return;
    setDocuments(docs =>
      docs.map(doc =>
        doc.file_id === runStatus.document_id
          ? { ...doc, processing_status: runStatus.processing_status }
          : doc,
      ),
    );
    if (runStatus.document_id === selectedDocumentId) {
      setSelectedDocumentProcessingStatus(runStatus.processing_status);
    }
  }, [runStatus]);

  useEffect(() => {
    setIsNewRdesLoaded(false);
    (async () => {
      if (!selectedDocumentId || selectedDocumentProcessingStatus != 4) return;
      try {
        const fetchedRdes: ExtractedRdes = await fetchRDEs(ProjectID, runID, selectedDocumentId);
        const transformedFetchedRdes = Object.fromEntries(
          Object.entries(fetchedRdes.doc_rdes).map(([key, value]) => {
            const updatedValue = value.value === 'NA' ? { ...value, value: '' } : value;
            return [key, updatedValue];
          }),
        );
        const filteredTableRdes = Object.values(fetchedRdes.table_rdes).map(rde => ({
          ...rde,
          table: {
            ...rde.table,
            rows: rde.table.rows.map(row =>
              Object.fromEntries(
                Object.entries(row).map(([name, element]) => {
                  const transformedValue = element.value === 'NA' ? '' : element.value;
                  return [
                    name,
                    {
                      ...element,
                      value: transformedValue,
                      coords: {
                        ...element.coords!,
                        id: element.id,
                      },
                    },
                  ];
                }),
              ),
            ),
          },
        }));

        setDocumentRdes(transformedFetchedRdes);
        setTables(filteredTableRdes);

        const mappedDocCoords: CoordinateData[] = Object.values(fetchedRdes.doc_rdes)
          .filter(rde => rde.coords)
          .map(rde => ({
            ...rde.coords!,
            pageNumber: rde.coords!.page,
            id: rde.id,
          }));

        setDocumentCoordinates(mappedDocCoords);
      } catch (error: any) {
        console.error('Error fetching RDEs:', error);

        setDocumentRdes({});
        setTables([]);
        setDocumentCoordinates([]);

        const errorMessage = error.message || 'An error occurred while fetching RDEs.';
        addNotification({
          title: 'Error',
          message: errorMessage,
          type: 'danger',
          sticky: true,
        });
      } finally {
        setIsNewRdesLoaded(true);
      }
    })();
  }, [selectedDocumentId, selectedDocumentProcessingStatus]);

  return (
    <HighlightModeProvider>
      <div className={styles.container}>
        <div className={styles.col} style={{ width: `${leftWidth}px` }}>
          <Accordion
            label="Document Management"
            headerContent={<OutputButton />}
            maxHeight="50%"
            nochevron>
            <DocumentManager
              documentProgress={documentProgress}
              documentVerification={documentVerification}
            />
          </Accordion>
          <Accordion
            nochevron
            label="RDEs"
            headerContent={activeDocumentName ? <div>{activeDocumentName}</div> : undefined}
            filterView={<RDEListAccordion />}
            contentStyles={{ backgroundColor: '#f5f6fa' }}
            maxHeight="50%">
            {activeTable === 'doc' ? <DocLevelTable /> : <TablesContainer />}
          </Accordion>
        </div>
        <Dragger leftWidth={leftWidth} setLeftWidth={setLeftWidth} />
        <div className={styles.col}>
          <Accordion label="File Viewer" maxHeight={'100%'} nochevron>
            <FileViewer />
          </Accordion>
        </div>
      </div>
    </HighlightModeProvider>
  );
};

export default VerificationStation;
