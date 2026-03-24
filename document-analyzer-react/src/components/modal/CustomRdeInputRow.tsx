import { Checkbox, Table, TextInput } from '@mantine/core';
import handleSelectRow from './utils/RdeSelection';
import { useRunModalContext } from './RunModalContext';
import React, { useRef, useState } from 'react';

interface Props {
  currentDocTypeId: number | undefined;
  customRdes: {
    [docTypeId: number]: { name: string; desc: string }[];
  };
  setCustomRdes: React.Dispatch<
    React.SetStateAction<{
      [docTypeId: number]: { name: string; desc: string }[];
    }>
  >;
  isNewRowBeingAdded: { [doctypeid: number]: boolean };
  setIsNewRowBeingAdded: React.Dispatch<React.SetStateAction<{ [doctypeid: number]: boolean }>>;
}

const CustomRdeInputRow = ({
  currentDocTypeId,
  customRdes,
  setCustomRdes,
  isNewRowBeingAdded,
  setIsNewRowBeingAdded,
}: Props): JSX.Element => {
  const { selectedRdeMap, setSelectedRdeMap } = useRunModalContext();
  const [customRde, setCustomRde] = useState<{ name: string; desc: string } | null>(null);
  const [inputError, setInputError] = useState<boolean | string>(false);
  const [checked, setChecked] = useState<boolean>(true);
  const deleteButtonRef = useRef<HTMLDivElement | null>(null);
  if (!currentDocTypeId) return <></>;

  /**
   * Handles Pressing enter to submit custom Rde
   * @param e
   */
  const handleEnterCustomRde = (e: React.KeyboardEvent<HTMLDivElement>) => {
    if (!currentDocTypeId) return;
    if (
      isNewRowBeingAdded[currentDocTypeId] &&
      !!customRde?.name &&
      !!customRde?.desc &&
      e.key === 'Enter'
    ) {
      setCustomRdes(prev => ({
        ...prev,
        [currentDocTypeId]: [...(prev[currentDocTypeId] || []), customRde],
      }));
      const updatedMap = handleSelectRow(customRde, false, selectedRdeMap, currentDocTypeId);
      setSelectedRdeMap(updatedMap);
      setIsNewRowBeingAdded(prev => ({ ...prev, [currentDocTypeId]: false }));
      setCustomRde({ name: '', desc: '' });
    }
  };

  /**
   * Submit Custom Rde when clicking off row, but does not blur when inner elements clicked
   * @param e
   */
  const handleBlurCustomRde = (event: React.FocusEvent<HTMLTableRowElement>) => {
    const relatedTarget = event.relatedTarget;
    if (event.currentTarget.contains(relatedTarget)) {
      return;
    }
    if (deleteButtonRef.current && deleteButtonRef.current.contains(relatedTarget)) {
      return;
    }
    if (!currentDocTypeId) return;
    if (isNewRowBeingAdded[currentDocTypeId] && !!customRde?.name && !!customRde?.desc) {
      setCustomRdes(prev => ({
        ...prev,
        [currentDocTypeId]: [...(prev[currentDocTypeId] || []), customRde],
      }));
      const updatedMap = handleSelectRow(customRde, false, selectedRdeMap, currentDocTypeId);
      setSelectedRdeMap(updatedMap);
      setIsNewRowBeingAdded(prev => ({ ...prev, [currentDocTypeId]: false }));
      setCustomRde({ name: '', desc: '' });
    }
  };
  /**
   * Handle Deleting and resetting Custom Rde Input
   */
  const handleCustomRdeInputDelete = () => {
    setIsNewRowBeingAdded(prev => ({
      ...prev,
      [currentDocTypeId]: false,
    }));
    setCustomRde(null);
  };

  return (
    <Table.Tr
      onKeyDown={handleEnterCustomRde}
      onBlur={handleBlurCustomRde}
      style={{
        cursor: 'pointer',
        backgroundColor: 'var(--mantine-color-blue-light)',
      }}>
      <Table.Td style={{ textAlign: 'center' }}>
        <Checkbox
          aria-label="Select row"
          checked={checked}
          onChange={event => {
            setChecked(prev => !prev);
            event.stopPropagation();
          }}
        />
      </Table.Td>
      <Table.Td>
        <TextInput
          placeholder="Enter Rde Name"
          onChange={e => {
            setInputError(false);
            if (
              customRdes[currentDocTypeId]?.some(existingRde => existingRde.name === e.target.value)
            ) {
              setInputError('Duplicate RDE name');
              return;
            }
            setCustomRde(prev => ({ name: e.target.value, desc: prev?.desc || '' }));
          }}
          error={inputError}
        />
      </Table.Td>
      <Table.Td>
        <TextInput
          placeholder="Enter Rde Desc"
          onChange={e => {
            setCustomRde(prev => ({
              name: prev?.name || '',
              desc: e.target.value,
            }));
          }}
        />
      </Table.Td>
      <Table.Td colSpan={3} style={{ textAlign: 'end', paddingRight: '2.5rem', cursor: 'pointer' }}>
        <span className="material-symbols-outlined" style={{ color: '#B2B2B2' }}>
          <div
            tabIndex={0} // Make the div focusable
            ref={deleteButtonRef}
            onClick={event => {
              handleCustomRdeInputDelete();
              event.stopPropagation();
            }}>
            delete
          </div>
        </span>
      </Table.Td>
    </Table.Tr>
  );
};
export default CustomRdeInputRow;
