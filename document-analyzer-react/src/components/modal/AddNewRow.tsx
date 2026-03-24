import { Table } from '@mantine/core';
import styles from './RunModal.module.css';
import React from 'react';

interface Props {
  setIsNewRowBeingAdded: React.Dispatch<React.SetStateAction<{ [doctypeid: number]: boolean }>>;
  currentDocTypeId: number | undefined;
}

const AddNewRow = ({ setIsNewRowBeingAdded, currentDocTypeId }: Props): JSX.Element => {
  return (
    <Table.Tr
      onClick={() => {
        if (!currentDocTypeId) return;
        setIsNewRowBeingAdded(prev => ({ ...prev, [currentDocTypeId]: true }));
      }}>
      <Table.Td></Table.Td>
      <Table.Td colSpan={1}>
        <div className={styles.add_new_rde} style={{ display: 'flex' }}>
          <span
            className="material-symbols-outlined"
            style={{ color: '#1E49E2', marginRight: '0.5rem' }}>
            add
          </span>
          <p style={{ color: '#1E49E2' }}>Add New Row</p>
        </div>
      </Table.Td>
    </Table.Tr>
  );
};
export default AddNewRow;
