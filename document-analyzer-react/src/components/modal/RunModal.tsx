import { Modal, Button } from '@mantine/core';
import styles from './RunModal.module.css';
import RunModalPage1 from './RunModalPage1';
import RunModalPage2 from './RunModalPage2';
import { useRunModalContext, RunModalProvider } from './RunModalContext'; // Import the context
import classes from '../FolderStructure/FolderStructure.module.css';
import createRun from '../../functions/createRun';
import { useState, useEffect } from 'react';
import { useParams } from 'react-router-dom';
import { useDisclosure } from '@mantine/hooks';
import { TriangleAlert } from 'lucide-react';
import RunData from '@/models/RunData';
import { useNotification } from '../Common/Notifications/NotificationProvider';
import fetchConfig from '@/functions/fetchConfig';
import { defaultConfig } from '@/models/ConfigData';

interface RunModalProps {
  opened: boolean;
  close: () => void;
  addRun: (newRun: any) => void;
  runs: RunData[];
}

const RunModalContent = ({ close, addRun, runs }: Omit<RunModalProps, 'opened'>) => {
  const [submitting, setSubmitting] = useState(false);
  const [usedRunNames, setUsedRunNames] = useState<string[]>([]);
  const {
    currentPage,
    setCurrentPage,
    selectedRdeMap,
    fileDocumentTypeMap,
    runsTableRows,
    resetModalState,
    isPage1Validated,
    selectedDocumentTypes,
    setConfig,
  } = useRunModalContext();

  const { ProjectID } = useParams();
  const [cancelModalOpened, { open, close: closeWarningModal }] = useDisclosure();

  //Load Modal Configs
  useEffect(() => {
    (async () => {
      try {
        const cg = await fetchConfig();
        setConfig(cg);
      } catch (error: any) {
        console.error('Error fetching config using default:', error);
        setConfig(defaultConfig);
      }
    })();
  }, []);

  useEffect(() => {
    if (runs) {
      setUsedRunNames(runs.map(run => run.run_name.toLowerCase().trim()));
    }
  }, [runs]);

  const { addNotification } = useNotification();

  const renderContent = () => {
    switch (currentPage) {
      case 1:
        return <RunModalPage1 usedRunNames={usedRunNames} />;
      case 2:
        return <RunModalPage2 />;
      default:
        return <RunModalPage1 usedRunNames={usedRunNames} />;
    }
  };

  const setPageHandler = () => {
    setCurrentPage(prev => prev + 1);
  };

  const backPageHandler = () => {
    setCurrentPage(prev => prev - 1);
  };

  const submitHandler = async () => {
    if (ProjectID) {
      setSubmitting(true);
      if (!runsTableRows.runName) throw new Error('Submitted run must have a name');
      setUsedRunNames(prev => [...prev, runsTableRows.runName!.toLowerCase()]);
      try {
        const new_run = await createRun(
          selectedRdeMap,
          fileDocumentTypeMap,
          ProjectID,
          runsTableRows.runName,
          runsTableRows.runDesc,
        );

        if (new_run) {
          addRun(new_run);

          addNotification({
            title: 'Success',
            message: 'Run created successfully.',
            type: 'success',
            sticky: false,
          });

          handleModalClose(); // Close modal on success
        }
      } catch (error: any) {
        setUsedRunNames(prev => prev.filter(name => name !== runsTableRows.runName!.toLowerCase()));
        console.error('Error creating run:', error);
        const errorMessage = error.message || 'An error occurred while creating the run.';
        addNotification({
          title: 'Error',
          message: errorMessage,
          type: 'danger',
          sticky: true,
        });
      } finally {
        setSubmitting(false);
      }
    } else {
      addNotification({
        title: 'Error',
        message: 'Project ID is missing.',
        type: 'danger',
        sticky: true,
      });
    }
  };

  const handleModalClose = () => {
    close();
    resetModalState();
  };

  const openWarningModal = () => {
    open();
  };
  const handleWarningModalClose = () => {
    closeWarningModal();
  };
  const handleCancelModalConfirm = () => {
    close();
    resetModalState();
  };
  const DeleteConfirmationWarning: React.FC<any> = ({ onConfirm, handleClose }) => {
    return (
      <div className={classes.notification_bg_color}>
        <div className={classes.card_top_container}>
          <div className={`${classes.notification_container} ${classes.warning_card}`}>
            <div className={classes.card_content_container}>
              <div className={classes.card_icon_container}>
                <TriangleAlert size={16.667} color="#EEB82A" />
              </div>
              <div className={classes.card_body}>
                <div className={classes.card_title}>
                  Are you sure you want to cancel the run creation?
                </div>
                <div>Unsaved changes will be lost</div>
              </div>
            </div>
          </div>
        </div>
        <div className={classes.card_button_container}>
          <div className={classes.card_button_section}>
            <Button variant="outline" onClick={handleClose}>
              No, Continue
            </Button>
            <Button onClick={onConfirm}>Yes, Cancel</Button>
          </div>
        </div>
      </div>
    );
  };

  return (
    <Modal
      opened={true}
      onClose={openWarningModal}
      closeOnClickOutside={false}
      title=""
      centered
      size="auto"
      classNames={{
        root: styles.mantine_modal_root,
        content: styles.modal_content,
        body: currentPage === 1 ? styles.mantine_modal_body1 : styles.mantine_modal_body2,
      }}>
      {renderContent()}
      <div className={styles.modal_footer}>
        <div className={styles.button_group}>
          {currentPage === 1 ? (
            <Button variant="outline" onClick={openWarningModal}>
              Cancel
            </Button>
          ) : (
            <Button variant="outline" onClick={backPageHandler}>
              Back
            </Button>
          )}
          {currentPage < 2 && (
            <Button
              disabled={!isPage1Validated.runName || !isPage1Validated.runOperation}
              onClick={setPageHandler}
              rightSection={<span className="material-symbols-outlined">chevron_right</span>}>
              Next
            </Button>
          )}
          {currentPage === 2 && (
            <Button
              onClick={submitHandler}
              disabled={
                submitting ||
                selectedRdeMap.some(
                  obj => obj.selected_rdes.length === 0 && obj.selected_custom_rdes.length === 0,
                ) ||
                selectedRdeMap.length === 0 ||
                !selectedDocumentTypes.every(docType =>
                  fileDocumentTypeMap.some(file => file.document_type_id === docType.id),
                )
              }>
              Submit
            </Button>
          )}
        </div>
        <Modal centered opened={cancelModalOpened} onClose={handleWarningModalClose} size="auto">
          <div className={classes.reclassification_container}>
            <DeleteConfirmationWarning
              handleClose={handleWarningModalClose}
              onConfirm={handleCancelModalConfirm}
            />
          </div>
        </Modal>
      </div>
    </Modal>
  );
};

// Wrap the RunModalContent with the provider
const RunModal = ({ opened, close, addRun, runs }: RunModalProps): JSX.Element => {
  return (
    <RunModalProvider>
      {opened && <RunModalContent close={close} addRun={addRun} runs={runs} />}
    </RunModalProvider>
  );
};

export default RunModal;
