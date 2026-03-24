import React from 'react';
import styles from './RDEList.module.css';
import { TriangleAlert } from 'lucide-react';
import { Button } from '@mantine/core';
import useDocumentReclassify from '@/hooks/useDocumentReclassify';
import DocumentTypeData from '@/models/DocumentTypeData';

interface ReclassificationWarningProps {
  newDocType: DocumentTypeData | null;
  handleClose: () => void;
}

const ReclassificationWarning: React.FC<ReclassificationWarningProps> = ({
  newDocType,
  handleClose,
}) => {
  const { handleDocumentReclassify } = useDocumentReclassify();
  const onCloseHandler = () => {};

  const handleReclassify = () => {
    if (newDocType !== null) {
      handleDocumentReclassify(newDocType);
    }
  };

  return (
    <div className={styles.notification_bg_color}>
      <div className={styles.card_top_container}>
        <div className={`${styles.notification_container} ${styles.warning_card}`}>
          <div className={styles.card_content_container}>
            <div className={styles.card_icon_container}>
              <TriangleAlert size={16.667} color="#EEB82A" />
            </div>
            <div className={styles.card_body}>
              <span className={styles.card_title}>
                Warning: This document will be reprocessed and new RDEs extracted
              </span>
              Please select an option below to continue
            </div>
          </div>

          <div className={styles.close_btn} onClick={() => onCloseHandler()}>
            <h6>Dismiss</h6>
          </div>
        </div>
      </div>
      <div className={styles.card_bottom_container}>
        Would you like to reclassify this document to type: <strong>{newDocType?.name}</strong>
      </div>
      <div className={styles.card_button_container}>
        <div className={styles.card_button_section}>
          <Button variant="outline" onClick={handleClose}>
            Cancel
          </Button>
          <Button onClick={handleReclassify}>Yes</Button>
        </div>
      </div>

      {/* <div className={styles.card_header}>
        <div className={styles.card_sub_header}>
          {getCardIcon()}{data.title}
        </div>
        <X size={14} onClick={() => onCloseHandler()} />
      </div>
      <div className={styles.card_body}>{data.message}</div> */}
    </div>
  );
};

export default ReclassificationWarning;
