import styles from './RunModal.module.css';
import { Divider, useCombobox, Popover, Button } from '@mantine/core';
import ModalPillSelect from '@/shared/ModalPillSelect';
import MantineDropZone from '../MantineDropZone/MantineDropZone';
import ModalUploadedFilesTable from './ModalUploadedFilesTable';
import { useRunModalContext } from './RunModalContext';
import { useEffect, useState } from 'react';
import fetchDocTypes from '../../functions/fetchDocTypes';
import DocumentTypeData from '@/models/DocumentTypeData';
import DocTypeSelectionTabs from './DocTypeSelectionTabs';
import RDESelectionTable from './RDESelectionTable';
import synchronizeDataWithSelectedDocTypes from './utils/synchronizeDocTypes';
import { useNotification } from '../Common/Notifications/NotificationProvider';

const RunModalPage2 = (): JSX.Element => {
  const {
    selectedDocumentTypes,
    setSelectedDocumentTypes,
    fileDocumentTypeMap,
    selectedRdeMap,
    setFileDocumentTypeMap,
    setSelectedRdeMap,
    config,
  } = useRunModalContext();
  const [documentTypes, setDocumentTypes] = useState<DocumentTypeData[]>([]);
  const [value, setValue] = useState<DocumentTypeData[]>(selectedDocumentTypes); // Local Selected DocTypes for Adding DocTypes on buttonClick
  const [currentSelection, setCurrentSelection] = useState<DocumentTypeData | null>(null);
  const [opened, setOpened] = useState(false);
  const combobox = useCombobox({
    onDropdownClose: () => combobox.resetSelectedOption(),
  });

  const { addNotification } = useNotification();

  /**
   * Fetches all avaliable Document Types on mount
   */
  useEffect(() => {
    (async () => {
      try {
        const newDocTypes = await fetchDocTypes();
        setDocumentTypes(newDocTypes);
      } catch (error: any) {
        console.error('Error fetching document types:', error);
        const errorMessage = error.message || 'An error occurred while fetching document types.';
        addNotification({
          title: 'Error',
          message: errorMessage,
          type: 'danger',
          sticky: true,
        });
      }
    })();
  }, []);

  /**
   *  When a user adds Document Types, select the first one
   * When user adds or removes doctypes, synchronize with selectedRdeMap and fileDocumentMap
   * updates local SelectedDoctypes with updated doctypes
   */
  useEffect(() => {
    const { updatedRdeMap, updatedFileDocumentTypeMap } = synchronizeDataWithSelectedDocTypes(
      selectedDocumentTypes,
      selectedRdeMap,
      fileDocumentTypeMap,
    );
    setSelectedRdeMap(updatedRdeMap);
    setFileDocumentTypeMap(updatedFileDocumentTypeMap);

    if (selectedDocumentTypes.length > 0) setCurrentSelection(selectedDocumentTypes[0]);
    if (selectedDocumentTypes.length < 1) {
      setCurrentSelection(null);
    }
    setValue(selectedDocumentTypes);
  }, [selectedDocumentTypes]);

  /**
   * Passes Locally selected doctypes to global variable and closes doctype selection modal
   */
  const handleAddDocType = () => {
    setSelectedDocumentTypes(value);
    setOpened(o => !o);
  };

  return (
    <div className={styles.modal_page_2}>
      <div className={styles.modal_2_header}>
        <p style={{ marginBottom: '0.5rem' }}>Operation: Data Extraction</p>
        <Divider color="#C9D3F8" />
      </div>
      <div className={styles.modal_2_step_1}>
        <div>
          <label htmlFor="combobox-field" className={styles.modal_label}>
            Step 1: Add document type(s) <span style={{ color: '#F69594' }}>*</span>
          </label>
          <p className={styles.modal_1_info}>
            Maximum of {config.maxDocumentTypes} document type(s) supported
          </p>
        </div>
      </div>
      <div className={styles.modal_2_tabs}>
        <Popover opened={opened} width={500} withArrow position="bottom-start" shadow="md">
          <Popover.Target>
            <div
              style={{ display: 'flex', gap: '0.375rem', cursor: 'pointer', width: 'fit-content' }}>
              <div
                style={{
                  display: 'flex',
                  gap: '1rem',
                  borderBottom: '1px solid #C9D3F8',
                  margin: '0.5rem',
                }}>
                <DocTypeSelectionTabs
                  currentSelection={currentSelection}
                  setCurrentSelection={setCurrentSelection}
                />
                {value.length < config.maxDocumentTypes && (
                  <div
                    role="button"
                    aria-label="Add document type"
                    style={{ display: 'flex', gap: '0.4rem' }}
                    onClick={() => setOpened(o => !o)}>
                    <span className="material-symbols-outlined" style={{ color: '#1E49E2' }}>
                      add_circle
                    </span>
                    <p className={styles.add_text}>Add</p>
                  </div>
                )}
              </div>
            </div>
          </Popover.Target>
          <Popover.Dropdown>
            <div className={styles.modal_popover}>
              <p>Step 1: Add document type(s) *</p>
              <ModalPillSelect
                data={documentTypes}
                value={value}
                setValue={setValue}
                maxDocumentTypes={config.maxDocumentTypes}
              />
              <div className={styles.button_group}>
                <Button onClick={() => setOpened(o => !o)}>Cancel</Button>
                <Button onClick={handleAddDocType}>Add</Button>
              </div>
            </div>
          </Popover.Dropdown>
        </Popover>
      </div>
      <div
        className={`${styles.modal_2_step_2} ${selectedDocumentTypes.length < 1 ? styles.disabled : ''}`}>
        <div
          style={{
            display: 'flex',
            flexDirection: 'column',
            width: '30%',
          }}>
          <label htmlFor="dropzone" className={styles.modal_label}>
            Step 2: Upload document(s) for processing <span style={{ color: '#F69594' }}> *</span>
          </label>
          <div
            style={{
              width: '100%',
              display: 'flex',
              flexDirection: 'column',
              gap: '1rem',
            }}>
            <MantineDropZone
              id="dropzone"
              currentSelection={currentSelection}
              maxFileSize={config.maxFileSize}
              maxFilesTotal={config.maxNumberFiles}
            />
            <div style={{ display: 'flex', justifyContent: 'space-between' }}>
              <div style={{ color: 'gray' }}>Only support docx, pdf</div>
            </div>
          </div>
          <div
            style={{
              width: '100%',
              display: 'flex',
              flexDirection: 'column',
              overflow: 'hidden',
            }}>
            <ModalUploadedFilesTable currentSelection={currentSelection} />
          </div>
        </div>
        <div
          style={{
            display: 'flex',
            flexDirection: 'column',
            width: '70%',
            height: '100%',
          }}
          className={`${fileDocumentTypeMap.some(t => t.document_type_id === currentSelection?.id) ? '' : styles.disabled}`}>
          <label className={styles.modal_label}>
            Step 3: Select data elements for extraction <span style={{ color: '#F69594' }}> *</span>
          </label>
          <RDESelectionTable currentDocTypeId={currentSelection?.id} />
        </div>
      </div>

      <Divider color="var(--mantine-color-cobaltblue-1)" />
    </div>
  );
};
export default RunModalPage2;
