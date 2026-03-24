import { useNotification } from '@/components/Common/Notifications/NotificationProvider';
import { useDocumentDataContext } from '@/components/VerificationStation/DocumentDataContext';
import { useSelectionContext } from '@/components/VerificationStation/SelectionContext';
import { useHighLightModeContext } from '@/components/VerificationStation/HighLightModeContext';
import createRde from '@/functions/createRde';
import updateRde from '@/functions/updateRde';
import CoordinateData from '@/models/CoordinateData';
import { useParams } from 'react-router-dom';

const useRdeUpdate = (): any => {
  const { setTables, setDocumentRdes } = useDocumentDataContext();
  const { setAddingNewRow } = useHighLightModeContext();
  const { selectedDocumentId } = useSelectionContext();
  const { ProjectID, runID } = useParams();

  const { addNotification } = useNotification();

  const handleCreateRde = async (
    elements: {
      tableName?: string;
      is_table: boolean;
      row_number?: number;
      name: string;
      element_id?: number;
      value: string;
      coord: Omit<CoordinateData, 'id'>;
      id?: number;
    }[],
  ) => {
    if (!selectedDocumentId || !ProjectID || !runID) {
      addNotification({
        title: 'Error',
        message: 'Missing required parameters to update RDE.',
        type: 'danger',
        sticky: true,
      });
      return;
    }
    try {
      setAddingNewRow(false);
      const newRdeArray = await createRde(
        ProjectID,
        runID,
        selectedDocumentId.toString(),
        elements,
      );

      const newRde = newRdeArray[0];

      if (newRde.is_table) {
        setTables(tables => {
          const tableIndex = tables.findIndex(t => t.name === newRde.table_name);
          if (tableIndex === -1) {
            throw new Error('Table to update not found');
          }

          return tables.map((table, index) => {
            if (index !== tableIndex) return table;

            // const rowToUpdate = table.table.rows[newRde.row_number - 1];
            const updatedRows = table.table.rows.map((row, index) => {
              if (index !== newRde.row_number) {
                return row;
              }
              // row is an object whose values are "rde" objects
              const updatedRow = Object.fromEntries(
                Object.entries(row).map(([key, rde]) =>
                  key === newRde.name ? [key, { ...rde, id: newRde.id }] : [key, rde],
                ),
              );
              return updatedRow;
            });

            return {
              ...table,
              table: {
                ...table.table,
                rows: updatedRows,
              },
            };
          });
        });
      } else {
        setDocumentRdes(prev =>
          Object.fromEntries(
            Object.entries(prev).map(([key, value]) => {
              const updatedValue =
                key === newRde.name
                  ? {
                      ...value,
                      id: newRde.id,
                      value: newRde.value,
                    }
                  : value;

              return [key, updatedValue];
            }),
          ),
        );
      }

      addNotification({
        title: 'Success',
        message: 'RDE updated successfully.',
        type: 'success',
        sticky: false,
      });
    } catch (error: any) {
      console.error('Error updating RDE:', error);
      const errorMessage = error.message || 'An error occurred while updating the RDE.';

      addNotification({
        title: 'Error',
        message: errorMessage,
        type: 'danger',
        sticky: true,
      });
      throw error;
    }
  };

  const handleUpdateRde = async (
    rdeID: number,
    updatedValue: string | undefined,
    coords: CoordinateData,
  ) => {
    if (!selectedDocumentId || !ProjectID || !runID) {
      addNotification({
        title: 'Error',
        message: 'Missing required parameters to update RDE.',
        type: 'danger',
        sticky: true,
      });
      return;
    }
    const newCoords = { ...coords, page: coords.page + 1 };

    try {
      await updateRde(selectedDocumentId, ProjectID, runID, rdeID, updatedValue || '', newCoords);

      addNotification({
        title: 'Success',
        message: 'RDE updated successfully.',
        type: 'success',
        sticky: false,
      });
    } catch (error: any) {
      console.error('Error updating RDE:', error);
      const errorMessage = error.message || 'An error occurred while updating the RDE.';

      addNotification({
        title: 'Error',
        message: errorMessage,
        type: 'danger',
        sticky: true,
      });
      throw error;
    }
  };

  return { handleUpdateRde, handleCreateRde };
};
export default useRdeUpdate;
