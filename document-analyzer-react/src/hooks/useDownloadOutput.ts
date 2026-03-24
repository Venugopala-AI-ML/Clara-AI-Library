import { useNotification } from '@/components/Common/Notifications/NotificationProvider';
import downloadOutput from '@/functions/downloadOutput';
import FullRunData from '@/models/FullRunData';
import RunData from '@/models/RunData';

const useDownloadOutput = (): any => {
  const { addNotification } = useNotification();

  const handleDownloadOutput = async (
    ProjectID: string | undefined,
    runID: string | undefined,
    run: FullRunData | RunData | null | undefined,
  ) => {
    if (!ProjectID || !runID || !run) {
      return;
    }

    try {
      const blob = await downloadOutput(ProjectID, runID);
      const downloadUrl = window.URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = downloadUrl;
      link.setAttribute('download', `${run?.run_name}_output`);
      document.body.appendChild(link);
      link.click();
      link.remove();
    } catch (error: any) {
      console.error('Error downloading output:', error);
      addNotification({
        title: 'Error',
        message: error.message || 'An error occurred while downloading run output.',
        type: 'danger',
        sticky: true,
      });
    }
  };

  return handleDownloadOutput;
};

export default useDownloadOutput;
