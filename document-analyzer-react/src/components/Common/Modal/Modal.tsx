import { Modal } from '@mantine/core';
import React from 'react';
import styles from './Modal.module.css';

interface ReusableModalProps {
  title: string;
  content: React.ReactNode;
  opened: boolean;
  onClose: () => void;
  width?: string;
  classNames?: {
    root?: string;
    overlay?: string;
    content?: string;
    header?: string;
    title?: string;
    closeButton?: string;
    body?: string;
  };
}

const ReusableModal: React.FC<ReusableModalProps> = ({
  title,
  content,
  opened,
  onClose,
  width,
  classNames,
}) => {
  return (
    <Modal.Root
      opened={opened}
      onClose={onClose}
      centered
      size={width}
      closeOnClickOutside={false}
      className={styles.modalPosition}
      classNames={{ root: classNames?.root }}>
      <Modal.Overlay className={classNames?.overlay} />
      <Modal.Content className={classNames?.content}>
        <Modal.Header className={classNames?.header}>
          <Modal.Title className={classNames?.title}>{title}</Modal.Title>
        </Modal.Header>
        <Modal.Body className={classNames?.body}>{content}</Modal.Body>
      </Modal.Content>
    </Modal.Root>
  );
};

export default ReusableModal;
