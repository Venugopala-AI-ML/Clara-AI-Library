import React, { useState, useEffect } from 'react';
import { Table } from '@mantine/core';
import { useNavigate, useParams } from 'react-router-dom';
import styles from './RunsPanel.module.css';
import Document from '@/models/DocumentData';
import fetchDocuments from '@/functions/fetchDocuments';
import ProjectFileTable from './ProjectFileTable';
import StatusIcon from '@/shared/StatusIcon/StatusIcon';
import VerifiedIcon from '@/shared/VerifiedIcon/VerifiedIcon';
import { useNotification } from '../Common/Notifications/NotificationProvider';
import InfoIcon from '@/shared/InfoIcon';
import RunData from '@/models/RunData';
import { toTitleCase } from '@/utils/documentManagerUtils';
import DateFormatter from '@/shared/DataFormatter';
import { useRunsDataContext } from './RunsDataContext';
import FilterableHeaders from './FilterableHeaders';
import RunStatus from '@/models/RunStatus.ts';
import useDownloadOutput from '@/hooks/useDownloadOutput';
import DeleteIcon from '@/shared/DeleteIcon/DeleteIcon';

interface ProjectRunsTableProps {
  selectedProjectId: string | undefined;
  setSelectedDocumentId: React.Dispatch<React.SetStateAction<number | null>>;
  runStatus: RunStatus | null;
}

interface ExpandedRowMeta {
  projectId: string;
  runId: number;
}

const ProjectRunsTable = ({
  selectedProjectId,
  setSelectedDocumentId,
  runStatus,
}: ProjectRunsTableProps): JSX.Element => {
  const [expandedRowId, setexpandedRowId] = useState<number | null>(null);
  const [expandedRowData, setExpandedRowData] = useState<Document[]>([]);
  const [expandedRowMeta, setExpandedRowMeta] = useState<ExpandedRowMeta | null>(null);
  const { ProjectName } = useParams();
  const navigate = useNavigate();
  const { addNotification } = useNotification();
  const { runs, setRuns } = useRunsDataContext();
  const handleDownloadOutput = useDownloadOutput();

  useEffect(() => {
    if (runStatus && expandedRowMeta) {
      if (expandedRowMeta.runId !== runStatus.run_id) return;
      setExpandedRowData(prevData => {
        const newArr = prevData.map(doc =>
          doc.file_id === runStatus.document_id
            ? { ...doc, processing_status: runStatus.document_status || 5 }
            : doc,
        );
        return newArr;
      });
    }
  }, [runStatus]);

  const handleRunClick = (
    selectedProjectId: string | undefined,
    run_id: number,
    run_name: string,
  ) => {
    if (!ProjectName) return;
    const encodedRunName = encodeURIComponent(run_name);
    const encodedProjectName = encodeURIComponent(ProjectName);
    navigate(
      `/VerificationStation/${selectedProjectId}/${encodedProjectName}/${run_id}/${encodedRunName}`,
    );
  };

  const handleExpandRow = async (run_id: number) => {
    setExpandedRowData([]);
    const runID = run_id.toString();
    setexpandedRowId(expandedRowId === run_id ? null : run_id);
    try {
      const documents = await fetchDocuments(selectedProjectId, runID);
      setExpandedRowData(documents);
      setExpandedRowMeta({ runId: run_id, projectId: selectedProjectId ?? '' });
    } catch (error: any) {
      console.error('Error fetching documents:', error);
      setExpandedRowMeta(null);
      setExpandedRowData([]);

      const errorMessage = error.message || 'An error occurred while fetching documents.';
      addNotification({
        title: 'Error',
        message: errorMessage,
        type: 'danger',
        sticky: true,
      });
    }
  };

  const handleDeleteRun = async (run_id: number) => {
    setRuns(runs => runs.filter(run => run.run_id !== run_id));
  };

  const handleFileClick = (documentId: number) => {
    setSelectedDocumentId(documentId);
  };

  const runsTableRows = runs
    ? runs.map((run: RunData, index: number) => (
        <React.Fragment key={run.run_id || index}>
          <Table.Tr className={expandedRowId === run.run_id ? styles.selected : styles.table_row}>
            <Table.Td>
              <div style={{ display: 'flex', alignItems: 'center', padding: '0.5rem' }}>
                <span
                  onClick={() => handleExpandRow(run.run_id)}
                  className={`chevron material-symbols-outlined ${expandedRowId === run.run_id ? styles.rotate_chevron : ''}`}
                  style={{ color: '#1e49e2', cursor: 'pointer' }}>
                  chevron_right
                </span>
                <span
                  className={`${styles.run_name}`}
                  onClick={() => handleRunClick(selectedProjectId, run.run_id, run.run_name)}>
                  {toTitleCase(run.run_name || 'run name not added yet')}
                </span>
                <InfoIcon text={run.description} style={{ marginLeft: 'auto' }} />
              </div>
            </Table.Td>
            <Table.Td style={{ textTransform: 'capitalize' }}>
              <div style={{ textAlign: 'left' }}>{run.operation}</div>
            </Table.Td>
            <Table.Td>
              <DateFormatter dateString={run.created_at} />
            </Table.Td>
            <Table.Td>
              <StatusIcon status={run.processing_status} />
            </Table.Td>
            <Table.Td>
              <VerifiedIcon
                status={run.verification_status}
                isProcessIncomplete={run.processing_status != 4}
              />
            </Table.Td>
            <Table.Td>
              <div className={styles.action}>
                <span
                  onClick={() => handleDownloadOutput(selectedProjectId, String(run.run_id), run)}
                  className={`material-symbols-outlined ${
                    run.processing_status === 4 && run.verification_status === 1
                      ? 'icon_regular'
                      : 'disabled_icon'
                  }`}>
                  download
                </span>
                <DeleteIcon
                  itemType={'Run'}
                  projectId={selectedProjectId}
                  runId={run.run_id}
                  handleDeletedItem={handleDeleteRun}
                />
              </div>
            </Table.Td>
          </Table.Tr>
          {expandedRowId === run.run_id && (
            <ProjectFileTable
              expandedRowData={expandedRowData}
              expandedRowMeta={expandedRowMeta}
              handleFileClick={handleFileClick}
            />
          )}
        </React.Fragment>
      ))
    : [];

  return (
    <div className={styles.runsTable}>
      {runs && runs?.length > 0 ? (
        <Table>
          <Table.Thead
            className={styles.headerRow}
            styles={{
              thead: { backgroundColor: 'var(--mantine-color-CobaltBlue-0)' },
            }}>
            <Table.Tr style={{ backgroundColor: '#FBFBFB', padding: '0.5rem' }}>
              <FilterableHeaders
                data={runs}
                setData={setRuns}
                sortableHeaders={[
                  { headerName: 'Run Name', sortType: 'string', sortKey: 'run_name' },
                  { headerName: 'Operation', sortType: 'string', sortKey: 'operation' },
                  { headerName: 'Date Created', sortType: 'date', sortKey: 'created_at' },
                  { headerName: 'Processed', sortType: 'status', sortKey: 'processing_status' },
                ]}
              />
              <Table.Th className={styles.headerCell}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.25rem' }}>
                  <span className="material-symbols-outlined">verified</span>
                  Verified
                </div>
              </Table.Th>
              <Table.Th className={styles.headerCell}>Actions</Table.Th>
            </Table.Tr>
          </Table.Thead>

          <Table.Tbody>{runsTableRows}</Table.Tbody>
        </Table>
      ) : (
        <p className={styles.noRunsMessage}>No runs are available for this project.</p>
      )}
    </div>
  );
};

export default ProjectRunsTable;
