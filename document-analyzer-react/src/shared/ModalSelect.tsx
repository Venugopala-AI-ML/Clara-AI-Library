import DocumentTypeData from '@/models/DocumentTypeData';
import { InputBase, Combobox, useCombobox, Input } from '@mantine/core';

interface ModalSelectProps {
  data: DocumentTypeData[];
  value: string | null;
  onChange: (val: { document_type: string; document_id: number } | null) => void; // Update type
}

const ModalSelect = ({ data, value, onChange }: ModalSelectProps): JSX.Element => {
  const combobox = useCombobox({
    onDropdownClose: () => combobox.resetSelectedOption(),
  });

  const options = data.map(item => (
    <Combobox.Option value={item.name} key={item.id}>
      <div style={{ display: 'flex', gap: '1rem' }}>
        <span
          className="material-symbols-outlined"
          style={{ color: '#1E49E2', width: '20px', height: '20px' }}>
          description
        </span>
        {item.name}
      </div>
    </Combobox.Option>
  ));

  return (
    <Combobox
      store={combobox}
      onOptionSubmit={val => {
        const selectedType = data.find(item => item.name === val); // Find selected object
        if (selectedType) {
          onChange({
            document_type: selectedType.name,
            document_id: selectedType.id,
          }); // Pass object to parent
        } else {
          onChange(null); // Pass null if no match is found
        }
        combobox.closeDropdown();
      }}>
      <Combobox.Target>
        <InputBase
          component="button"
          type="button"
          pointer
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

export default ModalSelect;
