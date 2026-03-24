import { Table } from '@mantine/core';
import styles from './RunsPanel.module.css';
import { useState } from 'react';
import sortTable, { sortDirection, sortType } from '@/utils/sortTable';
import { checkboxComparator } from '@/utils/comparator';
import { rde } from '@/models/RdeSelectionData';

interface DataRow {
  [key: string]: any;
}
interface Props<T> {
  label: string;
  sortType: sortType;
  data: T[];
  setData: React.Dispatch<React.SetStateAction<T[]>>;
  sortKey: string;
  customHeader?: React.ReactNode;
  colSpan?: number;
  checkboxData?: any[];
}

const HeaderWithFilter = <T extends DataRow>({
  label,
  sortType,
  data,
  setData,
  sortKey,
  customHeader,
  colSpan,
  checkboxData,
}: Props<T>): JSX.Element => {
  const [direction, setDirection] = useState<sortDirection>('desc');
  const [hasBeenSorted, setHasBeenSorted] = useState<boolean>(false);
  return (
    <Table.Th className={styles.headerCell} style={{ cursor: 'pointer' }} colSpan={colSpan}>
      <div
        className={styles.headerText}
        onClick={() => {
          const sortedTable =
            sortType === 'bool' && checkboxData
              ? sortTable<T>(data, sortType, sortKey, direction, (a, b) =>
                  checkboxComparator(
                    a as unknown as rde,
                    b as unknown as rde,
                    checkboxData?.[0],
                    checkboxData?.[1] || 0,
                  ),
                )
              : sortTable<T>(data, sortType, sortKey, direction);

          setData(sortedTable);

          if (!hasBeenSorted) {
            setHasBeenSorted(true);
            return;
          }

          setDirection(prevDirection => (prevDirection === 'asc' ? 'desc' : 'asc'));
        }}>
        {customHeader ? customHeader : <div style={{ alignSelf: 'center' }}>{label}</div>}
        {
          <span style={{ display: 'flex', alignItems: 'center' }}>
            {direction === 'asc' ? (
              <span
                className="material-symbols-outlined"
                style={{ color: '#B2B2B2', cursor: 'pointer' }}>
                arrow_drop_up
              </span>
            ) : (
              <span
                className="material-symbols-outlined"
                style={{ color: '#B2B2B2', cursor: 'pointer' }}>
                arrow_drop_down
              </span>
            )}
          </span>
        }
      </div>
    </Table.Th>
  );
};
export default HeaderWithFilter;
