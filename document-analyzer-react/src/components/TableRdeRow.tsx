import { Table } from '@mantine/core';

interface TableRdeRowProps {
  tableName: string;
  tableKey: string;
  rdeData: { [key: string]: string };
}

export const TableRdeRow: React.FC<TableRdeRowProps> = ({ tableName, tableKey, rdeData }) =>
  Object.keys(rdeData).length > 1 && ( //Check if a table has just one key, if it is then its not a table rde
    <Table.Tr key={`${tableName}-${tableKey}`}>
      <Table.Td style={{ cursor: 'pointer' }}>
        <div>{tableKey}</div>
      </Table.Td>
      <Table.Td>
        <div style={{ overflowY: 'scroll' }}>
          {Object.entries(rdeData).map(([key, value]) => (
            <div key={key}>{`${key}: ${value}`}</div>
          ))}
        </div>
      </Table.Td>
    </Table.Tr>
  );
