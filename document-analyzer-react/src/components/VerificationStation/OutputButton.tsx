import { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import { Button } from '@mantine/core';
import styles from './VerificationStation.module.css';
import outputIcon from '@/assets/generate_output.svg';
import generateOutput from '@/functions/generateOutput';
import { useDocumentDataContext } from '../VerificationStation/DocumentDataContext';
import { useSelectionContext } from './SelectionContext';
import { Loader } from '@mantine/core';
import { useNotification } from '../Common/Notifications/NotificationProvider';
import useDownloadOutput from '@/hooks/useDownloadOutput';

const OutputButton: React.FC = () => {
  const { ProjectID, runID } = useParams();
  const [isOutputGenerated, setIsOutputGenerated] = useState(false);
  const { loadedRun, documents } = useDocumentDataContext();
  const [isOutputGenerating, setIsOutputGenerating] = useState(false);
  const { isAllDocsVerified } = useSelectionContext();
  const [isLoading, setIsLoading] = useState(true);
  const { addNotification } = useNotification();
  const handleDownloadOutput = useDownloadOutput();

  useEffect(() => {
    setIsOutputGenerated(false);
  }, [documents.length]);

  useEffect(() => {
    if (!loadedRun) return;
    const fetchData = async () => {
      setIsOutputGenerated(loadedRun.is_output_generated);
      setIsLoading(false);
    };
    fetchData();
  }, [loadedRun]);

  useEffect(() => {
    const updateOutputStatus = async () => {
      if (!isAllDocsVerified) {
        setIsOutputGenerated(false);
      }
    };
    updateOutputStatus();
  }, [isAllDocsVerified]);

  const handleGenerateOutput = async (projectId: string | undefined, runID: string | undefined) => {
    try {
      setIsOutputGenerating(true);
      const result = await generateOutput(projectId, runID);
      if (result) {
        setIsOutputGenerated(true);
      }
    } catch (error: any) {
      console.error('Error generating output:', error);
      const errorMessage = error.message || 'An error occurred while generating run output.';
      addNotification({
        title: 'Error',
        message: errorMessage,
        type: 'danger',
        sticky: true,
      });
    } finally {
      setIsOutputGenerating(false);
    }
  };

  const isButtonDisabled = () => {
    if (!isAllDocsVerified || isOutputGenerating || isLoading || documents.length < 1) {
      return true;
    } else {
      return false;
    }
  };

  return (
    <div className={styles.output_button}>
      <Button
        radius="xl"
        disabled={isButtonDisabled()}
        onClick={() => {
          if (isOutputGenerated) {
            handleDownloadOutput(ProjectID, runID, loadedRun);
          } else {
            handleGenerateOutput(ProjectID, runID);
          }
        }}>
        <div className={styles.output_button_text}>
          <div>{isOutputGenerated ? 'Download Output' : 'Generate Output'}</div>
          <div>
            {isOutputGenerating ? <Loader size={20} /> : <img src={outputIcon} alt="Output Icon" />}
          </div>
        </div>
      </Button>
    </div>
  );
};

export default OutputButton;
