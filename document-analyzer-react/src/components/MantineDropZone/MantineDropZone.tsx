import { Stack, Text, rem, Loader, Button } from '@mantine/core';
import { Dropzone, DropzoneProps, MIME_TYPES } from '@mantine/dropzone';
import { X, Download } from 'lucide-react';
import styles from '@/components/MantineDropZone/MantineDropZone.module.css';
import DocumentTypeData from '@/models/DocumentTypeData';
import { useRunModalContext } from '../modal/RunModalContext';
import FileDocumentTypeData from '@/models/FileDocumentTypeMap';
import { useNotification } from '../Common/Notifications/NotificationProvider';

const MantineDropZone = ({
  loading,
  currentSelection,
  maxFileSize,
  maxFilesTotal,
  ...props
}: Partial<DropzoneProps> & {
  currentSelection: DocumentTypeData | null;
  maxFileSize: number;
  maxFilesTotal: number;
}): JSX.Element => {
  const { setFileDocumentTypeMap } = useRunModalContext();
  const { addNotification } = useNotification();

  /**
   * Accepts user uploaded files and adds them to File Doctype map
   * @param acceptedFiles
   */
  const handleDrop = (acceptedFiles: File[]) => {
    // Filter out 0 KB (empty) files
    const nonEmptyFiles = acceptedFiles.filter(file => file.size > 0);

    // If any files were excluded, you can notify the user
    if (nonEmptyFiles.length < acceptedFiles.length) {
      addNotification({
        title: 'Error',
        message: 'One or more files you tried to upload is empty (0 KB) and was not accepted.',
        type: 'danger',
        sticky: false,
      });
    }

    // Proceed only with the non-empty files
    if (!currentSelection) {
      console.error('No document type selected.');
      return;
    }

    setFileDocumentTypeMap(prevMap => {
      if (prevMap.length >= maxFilesTotal) {
        addNotification({
          title: 'Maximum Files Reached',
          message: `You have already reached the maximum of ${maxFilesTotal} files.`,
          type: 'warning',
          sticky: false,
        });
        return prevMap; // Do nothing
      }

      const maxAllowed = maxFilesTotal - prevMap.length;
      const existingFileNames = new Set(prevMap.map(file => file.fileName));

      const uniqueFiles: File[] = [];
      let ignoredCount = 0;

      for (const file of nonEmptyFiles) {
        if (uniqueFiles.length >= maxAllowed) {
          ignoredCount++;
          continue;
        }

        if (existingFileNames.has(file.name)) {
          addNotification({
            title: 'Error',
            message: `Duplicate file detected: ${file.name}`,
            type: 'danger',
            sticky: false,
          });
        } else {
          existingFileNames.add(file.name);
          uniqueFiles.push(file);
        }
      }

      if (ignoredCount > 0) {
        addNotification({
          title: 'Maximum Files Reached',
          message: `You can only upload ${maxFilesTotal} files in total. Some files were ignored.`,
          type: 'warning',
          sticky: false,
        });
      }

      const newFiles: FileDocumentTypeData[] = uniqueFiles.map((file: File) => ({
        fileName: file.name,
        document_type: currentSelection.name,
        document_type_id: currentSelection.id,
        file: file,
      }));

      return [...prevMap, ...newFiles];
    });
  };

  const loader: React.ReactNode = (
    <div className={styles.loader}>
      <Loader color="blue" />
      <Button variant="outline" color="#1E49E2">
        Cancel
      </Button>
    </div>
  );

  return (
    <Dropzone
      className={styles.root}
      loading={loading}
      loaderProps={{
        children: loader,
      }}
      onDrop={files => {
        handleDrop(files);
      }}
      maxSize={maxFileSize * 1024 ** 2}
      accept={[MIME_TYPES.docx, MIME_TYPES.pdf]}
      {...props}>
      <Stack justify="center" align="center" gap="xl" mih={120} style={{ pointerEvents: 'none' }}>
        <Dropzone.Accept>
          <Download style={{ width: rem(52), height: rem(52), color: '#1E49E2' }} />
        </Dropzone.Accept>
        <Dropzone.Reject>
          <X style={{ width: rem(52), height: rem(52), color: 'var(--mantine-color-red-6)' }} />
        </Dropzone.Reject>
        <Dropzone.Idle>
          <Download style={{ width: rem(52), height: rem(52), color: '#1E49E2' }} />
        </Dropzone.Idle>

        <div>
          <Text size="xl" inline ta="center">
            Drag your file or <a>browse</a>
          </Text>
          <Text size="sm" c="dimmed" inline mt={7} ta="center">
            Max {maxFileSize}MB files are allowed <br />
          </Text>
        </div>
      </Stack>
    </Dropzone>
  );
};

export default MantineDropZone;
