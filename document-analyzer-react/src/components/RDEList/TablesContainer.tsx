import { useDocumentDataContext } from '../VerificationStation/DocumentDataContext';
import TableLevelRdeTable from './TableLevelRdeTable';

const TablesContainer = (): JSX.Element[] => {
  const { tables } = useDocumentDataContext();
  return tables.map((table, index) => (
    <div key={index} style={{ overflow: 'hidden', padding: '1rem' }}>
      <TableLevelRdeTable table={table} />
    </div>
  ));
};
export default TablesContainer;
