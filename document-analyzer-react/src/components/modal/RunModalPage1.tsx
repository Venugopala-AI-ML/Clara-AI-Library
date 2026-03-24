import styles from './RunModal.module.css';
import { Divider, TextInput, Textarea, useCombobox, Input } from '@mantine/core';
import ModalPage1Select from '@/shared/ModalPage1Select';
import { useRunModalContext } from './RunModalContext';
import { useState } from 'react';

const RunModalPage1 = ({ usedRunNames }: { usedRunNames: string[] }): JSX.Element => {
  const { runsTableRows, setRunsTableRows, setIsPage1Validated } = useRunModalContext();
  const combobox = useCombobox({
    onDropdownClose: () => combobox.resetSelectedOption(),
  });
  const [inputError, setInputError] = useState<string | undefined>(undefined);

  return (
    <div className={styles.modal_page_1}>
      <div className={styles.modal_1_header}>
        <div>Create New Run</div>
        <Divider color="#C9D3F8" style={{ marginTop: '1rem' }} />
      </div>
      <div>
        <TextInput
          size="md"
          label="Assign a Run Name"
          value={runsTableRows.runName}
          styles={{
            input: { borderRadius: '4px', border: '1px solid #C9D3F8', background: '#FFF' },
          }}
          withAsterisk
          placeholder="Input placeholder"
          leftSection={
            <span className="material-symbols-outlined" style={{ color: '#1E49E2' }}>
              run_circle
            </span>
          }
          onChange={e => {
            setIsPage1Validated(prev =>
              e.target.value ? { ...prev, runName: true } : { ...prev, runName: false },
            );

            setRunsTableRows(prev => ({ ...prev, runName: e.target.value }));
            const newRunName = e.target.value.toLowerCase().trim();
            if (usedRunNames.some(name => name.toLowerCase().trim() === newRunName)) {
              setInputError('Cannot have duplicate run names');
              setIsPage1Validated(prev => ({ ...prev, runName: false }));
              return;
            }
            setInputError(undefined);
          }}
          error={inputError}
        />
      </div>
      <div className={styles.link_container}>
        <a
          href="https://kpmgus.sharepoint.com/:p:/r/sites/US-GenerativeAI-DocumentAnalyzerLD/Shared%20Documents/Document%20Analyzer%20LD/Document%20Analyzer%20Limited%20Deployment%20User%20Guide/Document%20Analyzer%20User%20Guide_Placeholder_TO%20BE%20UPDATED%20W%20FINAL.pptx?d=w3a922a26b46f4b5685169dbaa10a10c6&csf=1&web=1&e=ExHh1m"
          className={styles.help_link}
          target="_blank"
          rel="noreferrer">
          Help link?
        </a>
      </div>
      <div>
        <Textarea
          label="Enter a description"
          className={styles.desc_placeholder}
          placeholder="Description..."
          onChange={e => setRunsTableRows(prev => ({ ...prev, runDesc: e.target.value }))}
          size="md"
          styles={{
            input: { borderRadius: '4px', border: '1px solid #C9D3F8', background: '#FFF' },
          }}
        />
        <Divider my="xs" color="#C9D3F8" style={{ marginTop: '1rem' }} />
      </div>

      <div>
        <Input.Label required className={styles.modal_label}>
          Select an operation
        </Input.Label>
        <ModalPage1Select data={['Data Extraction']} size="md" />
        <Divider my="xs" color="#C9D3F8" style={{ marginTop: '1rem' }} />
      </div>
    </div>
  );
};
export default RunModalPage1;
