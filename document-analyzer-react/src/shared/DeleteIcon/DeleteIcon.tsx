import { useState } from 'react';
import deleteFile from '@/functions/deleteFile';
import deleteRun from '@/functions/deleteRun';
import { useNotification } from '@/components/Common/Notifications/NotificationProvider';
import { Loader } from '@mantine/core';

interface DeleteIconProps {
  itemType: 'Run' | 'File';
  itemId?: number;
  projectId: string | undefined;
  runId: number;
  handleDeletedItem: (id: number) => void;
}

const DeleteIcon: React.FC<DeleteIconProps> = ({
  itemType,
  itemId,
  projectId,
  runId,
  handleDeletedItem,
}) => {
  const [isLoading, setIsLoading] = useState<boolean>(false);
  const { addNotification } = useNotification();

  const handleItemDelete = async () => {
    setIsLoading(true);
    try {
      if (itemType === 'Run') {
        await deleteRun(Number(projectId), runId);
        handleDeletedItem(runId);
      } else if (itemType === 'File') {
        if (itemId && projectId) {
          await deleteFile(itemId, projectId, runId);
          handleDeletedItem(itemId);
        }
      }

      addNotification({
        title: 'Success',
        message: `${itemType} deleted successfully.`,
        type: 'success',
        sticky: false,
      });
      setIsLoading(false);
    } catch (error: any) {
      console.error(`Error deleting ${itemType}:`, error);
      const errorMessage = error.message || `An error occurred while deleting the ${itemType}.`;
      addNotification({
        title: 'Error',
        message: errorMessage,
        type: 'danger',
        sticky: true,
      });
      setIsLoading(false);
    }
  };

  return (
    <>
      {isLoading ? (
        <Loader size={16} />
      ) : (
        <span className={'material-symbols-outlined icon_regular'} onClick={handleItemDelete}>
          delete
        </span>
      )}
    </>
  );
};

export default DeleteIcon;
