import React from 'react';
import styles from './RunModal.module.css';
import { useRunModalContext } from './RunModalContext';
import DocumentTypeData from '@/models/DocumentTypeData';
interface Props {
  currentSelection: DocumentTypeData | null;
  setCurrentSelection: React.Dispatch<React.SetStateAction<DocumentTypeData | null>>;
}
const DocTypeSelectionTabs = ({ currentSelection, setCurrentSelection }: Props): JSX.Element => {
  const { selectedDocumentTypes, setSelectedDocumentTypes } = useRunModalContext();

  /**
   * When new doctype is selected, set currentSelection to that doctype
   */
  const handleSelectDocType = (
    event: React.MouseEvent<HTMLDivElement>,
    docType: DocumentTypeData,
  ) => {
    event.stopPropagation();
    setCurrentSelection(docType);
  };

  /**
   * When a user deletes a doc type, filter out all dependant state of that doctype
   */
  const handleDeleteDocType = (
    event: React.MouseEvent<HTMLSpanElement>,
    type: DocumentTypeData,
  ) => {
    event.stopPropagation();
    setSelectedDocumentTypes(prev => prev.filter(e => e.id != type.id));
  };

  const documentTypes = selectedDocumentTypes.map((docType, index) => {
    return (
      <div
        key={index}
        style={{ display: 'flex', gap: '0.5rem', cursor: 'pointer' }}
        className={`${currentSelection?.id === docType.id ? styles.selected_doc_type : ''}`}
        onClick={e => handleSelectDocType(e, docType)}>
        <span className="material-symbols-outlined" style={{ marginBottom: '1rem' }}>
          description
        </span>
        <div style={{ marginBottom: '1rem' }}>{docType.name}</div>
        <span
          style={{ marginBottom: '1rem' }}
          className="material-symbols-outlined"
          onClick={e => handleDeleteDocType(e, docType)}>
          close
        </span>
      </div>
    );
  });
  return (
    <div className={styles.document_types_container}>
      <div style={{ display: 'flex', gap: '1rem' }}>{documentTypes}</div>
    </div>
  );
};
export default DocTypeSelectionTabs;
