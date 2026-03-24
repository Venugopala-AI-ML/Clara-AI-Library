import { useEffect, useState } from 'react';
import ProjectRunsTable from './ProjectRunsTable';
import styles from './RunsPanel.module.css';
import RunModal from '../modal/RunModal';
import { useDisclosure } from '@mantine/hooks';
import { Accordion } from '@/shared/Accordion/Accordion';
import { useParams } from 'react-router-dom';
import RunStatus from '@/models/RunStatus.ts';
import RunData from '@/models/RunData';
import { Button } from '@mantine/core';
import { useRunsDataContext } from './RunsDataContext';

interface RunsPanelProps {
  runStatus: RunStatus | null;
}

const RunsPanel = ({ runStatus }: RunsPanelProps): JSX.Element => {
  const [opened, { open, close }] = useDisclosure(false);

  const { runs, setRuns, loadedRuns } = useRunsDataContext();
  const [, setSelectedDocumentId] = useState<number | null>(null);
  const { ProjectID, ProjectName } = useParams();

  useEffect(() => {
    if (!loadedRuns) return;
    setRuns(prevRuns => {
      if (!prevRuns) return [];
      // Filter out runs that no longer exist in loadedRuns
      const filteredPrevRuns = prevRuns.filter(run =>
        loadedRuns.some(loadedRun => loadedRun.run_id === run.run_id),
      );

      // Add new runs from loadedRuns
      const newRuns = loadedRuns.filter(
        loadedRun => !filteredPrevRuns.some(run => run.run_id === loadedRun.run_id),
      );

      return [...filteredPrevRuns, ...newRuns];
    });
  }, [loadedRuns]);

  useEffect(() => {
    if (runStatus && runs) {
      setRuns(prevData => {
        const newArr = prevData.map(run =>
          run.run_id === runStatus.run_id
            ? { ...run, processing_status: runStatus.run_status || 5 }
            : run,
        );
        return newArr;
      });
    }
  }, [runStatus]);

  const createRunHandler = () => {
    if (ProjectID) {
      open(); //opens modal and triggers run and runid creations
    }
  };

  const addRun = (newRun: RunData) => {
    setRuns(prevRuns => [...prevRuns, newRun]);
  };

  return (
    <div className={styles.container}>
      <div className={styles.upper_panels}>
        <div className={styles.accordionContainer}>
          <Accordion
            nochevron
            label={ProjectName ? `${ProjectName} - Runs` : 'Select a Project to begin'}
            headerContent={
              <div className={styles.project_table_header}>
                <div>
                  <Button
                    className={styles.create_run_button}
                    onClick={createRunHandler}
                    disabled={!ProjectName}>
                    Create New Run +
                  </Button>
                </div>
              </div>
            }>
            <ProjectRunsTable
              selectedProjectId={ProjectID}
              setSelectedDocumentId={setSelectedDocumentId}
              runStatus={runStatus}
            />
          </Accordion>
        </div>
      </div>
      <RunModal opened={opened} close={close} addRun={addRun} runs={runs} />
    </div>
  );
};

export default RunsPanel;
