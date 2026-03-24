import { Select, Button, Switch, Modal } from '@mantine/core';
import { useDisclosure } from '@mantine/hooks';
import { useState, useEffect } from 'react';
import ReclassificationWarning from './ReclassificationWarning';
import verifiedCheck from '@/assets/verified_check.svg';
import styles from './RDEList.module.css';
import { useSelectionContext } from '../VerificationStation/SelectionContext';
import { useDocumentDataContext } from '../VerificationStation/DocumentDataContext';
import useDocumentVerification from '@/hooks/useDocumentVerification';
import DocumentTypeData from '@/models/DocumentTypeData';
import { useHighLightModeContext } from '../VerificationStation/HighLightModeContext';

const RDEListAccordion = (): JSX.Element => {
  const { documents, documentTypes, tables } = useDocumentDataContext();
  const {
    selectedDocType,
    selectedDocumentId,
    activeDocumentName,
    activePdfBlob,
    setSelectedDocumentId,
    setActiveDocumentName,
    setSelectedDocType,
    setActiveTable,
    setSelectedDocumentVerification,
    selectedDocumentVerification,
    activeButton,
    setActiveButton,
  } = useSelectionContext();
  const { initialAnnotationsAdded } = useHighLightModeContext();
  const [opened, { open, close }] = useDisclosure(false);
  const [selectedDocTypeId, setSelectedDocTypeId] = useState<string | null>(
    selectedDocType?.id.toString() || null,
  );
  const [currentDocType, setCurrentDocType] = useState<DocumentTypeData | null>(selectedDocType);
  const { handleDocumentVerify, handleDocumentUnverify } = useDocumentVerification();
  const [toggleChecked, setToggleChecked] = useState(selectedDocumentVerification);
  const [prevDocType, setPrevDocType] = useState<DocumentTypeData | null>(null);

  // Create a safe version of documentTypes
  const safeDocumentTypes = documentTypes ?? [];

  // Create selectData ensuring no duplicates and all values are strings
  const selectData = safeDocumentTypes
    .filter(doc => doc.id != null) // Ensure `id` is not null or undefined
    .map(doc => ({
      label: doc.name,
      value: doc.id.toString(), // Convert `id` to string
    }));

  const uniqueSelectData = selectData.reduce<{ label: string; value: string }[]>((acc, doc) => {
    if (!acc.find(item => item.value === doc.value)) {
      acc.push(doc);
    } else {
      console.warn(`Duplicate id found for document: ${doc.label} with value: ${doc.value}`);
    }
    return acc;
  }, []);

  useEffect(() => {
    setCurrentDocType(selectedDocType);
    setSelectedDocTypeId(selectedDocType?.id.toString() || null);
  }, [selectedDocType]);

  useEffect(() => {
    setToggleChecked(selectedDocumentVerification);
  }, [selectedDocumentVerification]);

  const handleModalClose = () => {
    setSelectedDocType(prevDocType);
    setSelectedDocTypeId(prevDocType?.id.toString() || null);
    close();
  };

  const handleToggleChange = async (event: React.ChangeEvent<HTMLInputElement>) => {
    const newCheckedValue = event.currentTarget.checked;
    if (!activePdfBlob) {
      return;
    }
    if (newCheckedValue) {
      handleDocumentVerify();
      setToggleChecked(true);
    } else {
      handleDocumentUnverify();
      setToggleChecked(false);
    }
  };

  const handleButtonClick = (button: 'doc' | 'table') => {
    setActiveButton(button);
    setActiveTable(button);
  };

  const handleReclassify = (value: string | null) => {
    setPrevDocType(selectedDocType);
    setSelectedDocTypeId(value);
    handleDocumentUnverify();
    if (!value) {
      setCurrentDocType(null);
      return;
    }

    const foundDoc = safeDocumentTypes.find(d => d.id.toString() === value) || null;
    setCurrentDocType(foundDoc);
    open();
  };
  const handleNextDocument = () => {
    const currentDocIndex = documents.findIndex(doc => doc.file_name === activeDocumentName);
    if (currentDocIndex < documents.length - 1) {
      const nextDoc = documents[currentDocIndex + 1];
      setActiveDocumentName(nextDoc.file_name);
      setSelectedDocType(nextDoc.document_type);
      setSelectedDocumentId(nextDoc.file_id);
      setSelectedDocumentVerification(nextDoc.verification_status === 1);
    }
  };

  const isLastDocument = () => {
    if (!documents || documents?.length === 0) {
      return true;
    } else {
      const lastDocumentId = documents[documents.length - 1].file_id;
      return selectedDocumentId === lastDocumentId;
    }
  };

  return (
    <div className={styles.filter_container}>
      <div className={styles.classification_container}>
        <Select
          placeholder="Select Document"
          label={<div className={styles.filter_header_text}>Document Classification</div>}
          data={uniqueSelectData}
          value={selectedDocTypeId}
          className={styles.dropdown_field}
          onChange={handleReclassify}
        />
        <Modal.Root centered opened={opened} onClose={handleModalClose} size="auto">
          <Modal.Body>
            <Modal.Overlay>
              <Modal.Content>
                <div className={styles.reclassification_container}>
                  <ReclassificationWarning
                    handleClose={handleModalClose}
                    newDocType={currentDocType}
                  />
                </div>
              </Modal.Content>
            </Modal.Overlay>
          </Modal.Body>
        </Modal.Root>

        <div className={styles.button_container}>
          <Button
            onClick={() => handleButtonClick('doc')}
            classNames={{
              root: `${styles.doc_level_button} ${activeButton === 'table' ? styles.unselected : ''}`,
            }}
            radius={'3.5rem 0rem 0rem 3.5rem'}
            variant={activeButton === 'doc' ? 'filled' : 'outline'}>
            <div className={styles.filter_button_text}>Doc Level Review</div>
          </Button>
          <Button
            onClick={() => {
              if (tables?.length < 1) return;
              handleButtonClick('table');
            }}
            className={`${styles.table_level_button} ${
              tables?.length < 1 ? styles.disabled : ''
            } ${activeButton === 'doc' ? styles.unselected : ''}`}
            radius={'0rem 3.5rem 3.5rem 0rem'}>
            <div className={styles.filter_button_text}>Table Level Review</div>
          </Button>
        </div>
      </div>

      <div className={styles.verified_container}>
        <div className={styles.verified_inner}>
          <div className={styles.verified_secondary}>
            <div className={styles.verified_header}>
              <div className={styles.verified_text}>
                <img src={verifiedCheck} alt="verified-check" />
                Verified
              </div>
              <div>
                <Switch
                  checked={toggleChecked}
                  onChange={handleToggleChange}
                  disabled={!initialAnnotationsAdded}
                />
              </div>
            </div>
            {/* Horizontal Divider */}
            <svg
              xmlns="http://www.w3.org/2000/svg"
              width="203"
              height="2"
              viewBox="0 0 203 2"
              fill="none">
              <path d="M0 1L203 0.999982" stroke="#F6F6F6" />
            </svg>
            <div>
              <Button
                className={styles.next_doc_button}
                disabled={!toggleChecked || isLastDocument()}>
                <div className={styles.next_doc_button_text} onClick={handleNextDocument}>
                  Next Document {'>'}
                </div>
              </Button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default RDEListAccordion;
