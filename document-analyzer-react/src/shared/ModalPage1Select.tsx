import { useEffect, useState } from 'react';
import { Input, InputBase, Combobox, useCombobox } from '@mantine/core';
import { useRunModalContext } from '@/components/modal/RunModalContext';

interface ModalSelectProps {
  data: string[];
  size?: 'xs' | 's' | 'md' | 'lg' | 'xl';
}

const ModalPage1Select = ({ data, size }: ModalSelectProps): JSX.Element => {
  const { runsTableRows, setRunsTableRows, setIsPage1Validated } = useRunModalContext();
  const combobox = useCombobox({
    onDropdownClose: () => combobox.resetSelectedOption(),
  });
  const [value, setValue] = useState<string | null>(null);
  useEffect(() => {
    if (!runsTableRows.runOperation) return;
    setValue(runsTableRows.runOperation);
  }, [runsTableRows.runOperation]);
  const options = data.map(item => (
    <Combobox.Option value={item} key={item}>
      <div style={{ display: 'flex', gap: '1rem' }}>
        <span
          className="material-symbols-outlined"
          style={{ color: '#1E49E2', width: '20px', height: '20px' }}>
          description
        </span>
        {item}
      </div>
    </Combobox.Option>
  ));
  return (
    <Combobox
      store={combobox}
      onOptionSubmit={val => {
        setIsPage1Validated(prev =>
          val === 'Data Extraction'
            ? { ...prev, runOperation: true }
            : { ...prev, runOperation: false },
        );
        setValue(val);
        setRunsTableRows(prev => ({ ...prev, runOperation: val }));

        combobox.closeDropdown();
      }}>
      <Combobox.Target>
        <InputBase
          size={size || 'md'}
          component="button"
          value={runsTableRows.runOperation}
          type="button"
          pointer
          styles={{
            input: { borderRadius: '4px', border: '1px solid #C9D3F8', background: '#FFF' },
          }}
          rightSection={<Combobox.Chevron />}
          leftSection={
            <span className="material-symbols-outlined" style={{ color: '#1E49E2' }}>
              description
            </span>
          }
          rightSectionPointerEvents="none"
          onClick={() => combobox.toggleDropdown()}>
          {value || <Input.Placeholder>Pick value</Input.Placeholder>}
        </InputBase>
      </Combobox.Target>

      <Combobox.Dropdown>
        <Combobox.Options>{options}</Combobox.Options>
      </Combobox.Dropdown>
    </Combobox>
  );
};
export default ModalPage1Select;
