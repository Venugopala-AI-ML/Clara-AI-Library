import { useState } from 'react';
import { PillsInput, Pill, Combobox, CheckIcon, Group, useCombobox } from '@mantine/core';
import DocumentTypeData from '@/models/DocumentTypeData';

const ModalPillSelect = ({
  data,
  value,
  setValue,
  maxDocumentTypes,
}: {
  data: DocumentTypeData[];
  value: DocumentTypeData[];
  setValue: React.Dispatch<React.SetStateAction<DocumentTypeData[]>>;
  maxDocumentTypes: number;
}): JSX.Element => {
  const combobox = useCombobox({
    onDropdownClose: () => combobox.resetSelectedOption(),
    onDropdownOpen: () => combobox.updateSelectedOptionIndex('active'),
  });

  const [search, setSearch] = useState('');

  const handleValueSelect = (doctype: DocumentTypeData) =>
    setValue(current =>
      current.some(v => v.id === doctype.id)
        ? current.filter(v => v.id !== doctype.id)
        : current.length < maxDocumentTypes
          ? [...current, doctype]
          : current,
    );

  const handleValueRemove = (item: DocumentTypeData) =>
    setValue(current => current.filter(v => v.id !== item.id));

  const values = value.map(item => (
    <Pill key={item.id} withRemoveButton onRemove={() => handleValueRemove(item)}>
      {item.name}
    </Pill>
  ));

  const options = data
    .filter(item => item.name.toLowerCase().includes(search.trim().toLowerCase()))
    .map(item => (
      <Combobox.Option
        value={item.id.toString()}
        key={item.id}
        active={value.some(v => v.id === item.id)}
        disabled={value.length >= maxDocumentTypes && !value.some(v => v.id === item.id)}>
        <Group gap="sm">
          {value.some(v => v.id === item.id) ? <CheckIcon size={12} /> : null}
          <span>{item.name}</span>
        </Group>
      </Combobox.Option>
    ));

  return (
    <div>
      <Combobox
        store={combobox}
        onOptionSubmit={val => {
          if (value.length >= maxDocumentTypes) return;
          const selectedItem = data.find(item => item.id === Number(val));
          if (selectedItem) {
            handleValueSelect(selectedItem);
          }
        }}
        styles={{
          dropdown: {
            overflowY: 'scroll',
            maxHeight: '300px',
          },
        }}>
        <Combobox.DropdownTarget>
          <PillsInput
            onClick={() => combobox.openDropdown()}
            rightSection={<Combobox.Chevron />}
            leftSection={
              <span className="material-symbols-outlined" style={{ color: '#1E49E2' }}>
                description
              </span>
            }>
            <Pill.Group>
              {values}

              <Combobox.EventsTarget>
                <PillsInput.Field
                  id="combobox-field"
                  onFocus={() => combobox.openDropdown()}
                  onBlur={() => combobox.closeDropdown()}
                  value={search}
                  placeholder="Select"
                  onChange={event => {
                    combobox.updateSelectedOptionIndex();
                    setSearch(event.currentTarget.value);
                  }}
                  onKeyDown={event => {
                    if (event.key === 'Backspace' && search.length === 0) {
                      event.preventDefault();
                      handleValueRemove(value[value.length - 1]);
                    }
                  }}
                />
              </Combobox.EventsTarget>
            </Pill.Group>
          </PillsInput>
        </Combobox.DropdownTarget>

        <Combobox.Dropdown>
          <Combobox.Options>
            {options.length > 0 ? options : <Combobox.Empty>Nothing found...</Combobox.Empty>}
          </Combobox.Options>
        </Combobox.Dropdown>
      </Combobox>
    </div>
  );
};
export default ModalPillSelect;
