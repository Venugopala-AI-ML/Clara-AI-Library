import { Checkbox, Table, TextInput } from '@mantine/core';
import fetchRDEOptions from '../../functions/fetchRdeOption.ts';
import { useEffect, useRef, useState } from 'react';
import { useRunModalContext } from './RunModalContext.tsx';
import RdeOption, { rde } from '@/models/RdeSelectionData.ts';
import { useNotification } from '../Common/Notifications/NotificationProvider.tsx';
import handleSelectRow from './utils/RdeSelection.ts';
import AddNewRow from './AddNewRow.tsx';
import CustomRdeInputRow from './CustomRdeInputRow.tsx';
import FilterableHeaders from '../ProjectPage/FilterableHeaders.tsx';

interface RDESelectionTableProps {
  currentDocTypeId: number | undefined;
}

const RDESelectionTable = ({ currentDocTypeId }: RDESelectionTableProps): JSX.Element => {
  const [RDEOptions, setRDEOptions] = useState<RdeOption[]>([]);
  const [filteredOptions, setFilteredOptions] = useState<RdeOption[]>(RDEOptions);
  const [customRdes, setCustomRdes] = useState<{
    [docTypeId: number]: { name: string; desc: string }[];
  }>({});
  const { selectedRdeMap, setSelectedRdeMap } = useRunModalContext();
  const [loading, setLoading] = useState<boolean>(false);
  const [cachedOptions, setCachedOptions] = useState<{ [doctypeid: number]: rde[] } | null>(null);
  const [isApiBeenCalled, setIsApiBeenCalled] = useState<{
    [doctypeid: number]: boolean;
  } | null>(null);

  const tableContainerRef = useRef<HTMLDivElement | null>(null);
  const [tableHeight, setTableHeight] = useState(585);
  const [isNewRowBeingAdded, setIsNewRowBeingAdded] = useState<{ [doctypeid: number]: boolean }>(
    {},
  );
  const rowHeight = 16 * 1.55 + 10;
  const rowsNeeded = Math.floor(tableHeight / rowHeight);
  const placeholdersCount = Math.max(
    0,
    rowsNeeded - (filteredOptions?.flatMap(opt => opt.rde_choices).length || 0),
  );

  const { addNotification } = useNotification();

  useEffect(() => {
    // Function to measure the table container's height
    if (tableContainerRef.current) {
      setTableHeight(tableContainerRef.current.offsetHeight);
    }
  }, []);

  /**
   * Updates local copy filtered Array for filtering
   */
  useEffect(() => {
    setFilteredOptions(RDEOptions);
  }, [RDEOptions]);

  /**
   * Loads Table with Rde Options when selected doc type changes
   */
  useEffect(() => {
    setLoading(true);
    if (!currentDocTypeId) return;
    const getRDEOptions = async () => {
      if (isApiBeenCalled && isApiBeenCalled[currentDocTypeId]) {
        if (!cachedOptions) return;
        setRDEOptions([
          { document_type: currentDocTypeId, rde_choices: cachedOptions[currentDocTypeId] },
        ]);
      }
      try {
        const options = await fetchRDEOptions([currentDocTypeId]);
        setLoading(false);
        setRDEOptions(options);
        setCachedOptions(prev => ({
          ...prev,
          [currentDocTypeId]: options[0].rde_choices,
        }));

        setIsApiBeenCalled(prev => ({
          ...prev,
          [currentDocTypeId]: true,
        }));
      } catch (error: any) {
        setLoading(false);
        console.error('Failed to fetch RDE options:', error);
        const errorMessage = error.message || 'An error occurred while fetching RDE options.';
        addNotification({
          title: 'Error',
          message: errorMessage,
          type: 'danger',
          sticky: true,
        });
      }
    };

    getRDEOptions();
  }, [currentDocTypeId]);

  useEffect(() => {
    if (isNewRowBeingAdded) {
      scrollToBottom();
    }
  }, [isNewRowBeingAdded]);

  /**
   * Filters Rde options based on search term, if search term is empty then all Rde Options displayed again
   * @param e
   */
  const handleSearch = (e: React.ChangeEvent<HTMLInputElement>) => {
    const searchTerm = e.target.value.toLowerCase();
    const filtered = RDEOptions?.map(option => ({
      ...option,
      rde_choices: option.rde_choices.filter(
        rde =>
          rde.element_name.toLowerCase().includes(searchTerm) ||
          (rde.element_description && rde.element_description.toLowerCase().includes(searchTerm)),
      ),
    })).filter(option => option.rde_choices.length > 0);
    setFilteredOptions(filtered || []);
  };

  const scrollToBottom = () => {
    if (tableContainerRef.current) {
      tableContainerRef.current.scrollTop = tableContainerRef.current.scrollHeight;
    }
  };

  const placeholderRows = !currentDocTypeId
    ? Array(placeholdersCount)
        .fill(null)
        .map((_, idx) => (
          <Table.Tr key={`placeholder-${idx}`}>
            <Table.Td colSpan={3} style={{ textAlign: 'center', height: `${rowHeight}px` }}>
              &nbsp;
            </Table.Td>
          </Table.Tr>
        ))
    : [];
  const getCurrentRdeChoices = (filteredOptions: RdeOption[], currentDocTypeId: number): rde[] => {
    return filteredOptions.find(o => o.document_type === currentDocTypeId)?.rde_choices || [];
  };

  // Function to create a setter for the current rde_choices
  const setCurrentRdeChoices = (
    setFilteredOptions: React.Dispatch<React.SetStateAction<RdeOption[]>>,
    currentDocTypeId: number,
  ): React.Dispatch<React.SetStateAction<rde[]>> => {
    return (valueOrUpdater: React.SetStateAction<rde[]>) => {
      setFilteredOptions(prev => {
        return prev.map(option => {
          if (option.document_type === currentDocTypeId) {
            const updatedRdeChoices =
              typeof valueOrUpdater === 'function'
                ? valueOrUpdater(option.rde_choices)
                : valueOrUpdater;

            return { ...option, rde_choices: updatedRdeChoices };
          }
          return option;
        });
      });
    };
  };

  const customHeaders = (
    <Table.Tr>
      <FilterableHeaders
        data={getCurrentRdeChoices(filteredOptions, currentDocTypeId || 0)}
        setData={setCurrentRdeChoices(setFilteredOptions, currentDocTypeId || 0)}
        checkboxData={[selectedRdeMap, currentDocTypeId]}
        sortableHeaders={[
          { headerName: 'Select', sortType: 'bool', sortKey: 'fileName' },
          { headerName: 'Name', sortType: 'string', sortKey: 'element_name' },
        ]}
      />
      <Table.Th>Description</Table.Th>
      <Table.Th colSpan={2}>
        <TextInput
          key="text-input"
          placeholder="Search"
          leftSection={
            <span className="material-symbols-outlined" style={{ color: '#1E49E2' }}>
              search
            </span>
          }
          onChange={handleSearch}
        />
      </Table.Th>
      <Table.Th>{/*Do Not Remove this, used for spacing*/}</Table.Th>
    </Table.Tr>
  );

  //Custom Rde rows appended to end of selected rdes table
  const customRowJsx = currentDocTypeId
    ? (customRdes[currentDocTypeId] || []).map((customRde, index) => {
        if (!currentDocTypeId) return <></>;
        return (
          <Table.Tr
            key={index}
            onClick={() => {
              const updatedRdeMap = handleSelectRow(
                customRde,
                selectedRdeMap
                  .find(RdeMap => RdeMap.document_type === currentDocTypeId)
                  ?.selected_custom_rdes.includes(customRde),
                selectedRdeMap,
                currentDocTypeId,
              );
              setSelectedRdeMap(updatedRdeMap);
            }}
            style={{
              cursor: 'pointer',
              backgroundColor: selectedRdeMap
                .find(RdeMap => RdeMap.document_type === currentDocTypeId)
                ?.selected_custom_rdes.includes(customRde)
                ? 'var(--mantine-color-blue-light)'
                : undefined,
            }}>
            <Table.Td style={{ textAlign: 'center' }}>
              <Checkbox
                aria-label="Select row"
                checked={selectedRdeMap
                  .find(RdeMap => RdeMap.document_type === currentDocTypeId)
                  ?.selected_custom_rdes.includes(customRde)}
                onChange={event => {
                  event.stopPropagation();
                  const updatedRdeMap = handleSelectRow(
                    customRde,
                    selectedRdeMap
                      .find(RdeMap => RdeMap.document_type === currentDocTypeId)
                      ?.selected_custom_rdes.includes(customRde),
                    selectedRdeMap,
                    currentDocTypeId,
                  );
                  setSelectedRdeMap(updatedRdeMap);
                }}
              />
            </Table.Td>
            <Table.Td>{customRde.name}</Table.Td>
            <Table.Td
              colSpan={4}
              style={{
                whiteSpace: 'normal', // Allows text to wrap to the next line
                wordBreak: 'break-word', // Breaks long words to prevent overflow
                overflow: 'hidden', // Ensures no overflow happens
              }}>
              <div style={{ display: 'flex' }}>
                <div style={{ width: '100%' }}>{customRde.desc}</div>
                <div
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    textAlign: 'end',
                    paddingRight: '1rem',
                    cursor: 'pointer',
                  }}>
                  <span
                    className="material-symbols-outlined"
                    style={{ color: '#B2B2B2' }}
                    onClick={event => {
                      if (!currentDocTypeId) return;
                      setSelectedRdeMap(prev => {
                        const targetMap = prev.find(
                          RdeMap => RdeMap.document_type === currentDocTypeId,
                        );
                        if (!targetMap) return prev;
                        const updatedTargetMap = {
                          ...targetMap,
                          selected_custom_rdes: targetMap.selected_custom_rdes.filter(
                            rde => rde.name !== customRde.name,
                          ),
                        };
                        return prev.map(map =>
                          map.document_type === currentDocTypeId ? updatedTargetMap : map,
                        );
                      });
                      setCustomRdes(prev => {
                        if (!prev[currentDocTypeId]) return prev;
                        const updatedArray = prev[currentDocTypeId].filter(
                          rde => rde.name !== customRde.name,
                        );
                        return {
                          ...prev,
                          [currentDocTypeId]: updatedArray,
                        };
                      });
                      event.stopPropagation();
                    }}>
                    <div>delete</div>
                  </span>
                </div>
              </div>
            </Table.Td>
          </Table.Tr>
        );
      })
    : [];
  const rows = (
    currentDocTypeId && filteredOptions && filteredOptions.length > 0
      ? filteredOptions.flatMap(option =>
          option.document_type === currentDocTypeId
            ? option.rde_choices.map(rde => {
                return (
                  <Table.Tr
                    key={rde.element_id}
                    onClick={e => {
                      if ((e.target as HTMLElement).tagName === 'INPUT') {
                        return; //Ignores checkbox propogated click event
                      }
                      const updatedRdeMap = handleSelectRow(
                        rde.element_id,
                        selectedRdeMap
                          .find(RdeMap => RdeMap.document_type === currentDocTypeId)
                          ?.selected_rdes.includes(rde.element_id),
                        selectedRdeMap,
                        currentDocTypeId,
                      );
                      setSelectedRdeMap(updatedRdeMap);
                    }}
                    style={{
                      cursor: 'pointer',
                      backgroundColor: selectedRdeMap
                        .find(RdeMap => RdeMap.document_type === currentDocTypeId)
                        ?.selected_rdes.includes(rde.element_id)
                        ? 'var(--mantine-color-blue-light)'
                        : undefined,
                    }}>
                    <Table.Td style={{ textAlign: 'center' }}>
                      <Checkbox
                        aria-label="Select row"
                        onChange={e => {
                          e.stopPropagation();

                          const updatedRdeMap = handleSelectRow(
                            rde.element_id,
                            selectedRdeMap
                              .find(RdeMap => RdeMap.document_type === currentDocTypeId)
                              ?.selected_rdes.includes(rde.element_id),
                            selectedRdeMap,
                            currentDocTypeId,
                          );
                          setSelectedRdeMap(updatedRdeMap);
                        }}
                        checked={selectedRdeMap
                          .find(RdeMap => RdeMap.document_type === currentDocTypeId)
                          ?.selected_rdes.includes(rde.element_id)}
                      />
                    </Table.Td>
                    <Table.Td>{rde.element_name}</Table.Td>
                    <Table.Td colSpan={4}>
                      {rde.element_description ||
                        'DESC PLACEHOLDERDESC PLACEHOLDERDESC PLACEHOLDERDESC PLACEHOLDERDESC PLACEHOLDER'}
                    </Table.Td>
                  </Table.Tr>
                );
              })
            : [],
        )
      : []
  ).concat(customRowJsx, placeholderRows);

  return (
    <div
      ref={tableContainerRef}
      style={{
        display: 'flex',
        flexDirection: 'column',
        width: '100%',
        height: '100%',
        overflowY: 'scroll',
        borderRadius: '4px',
        border: '1px solid #c9d3f8',
      }}>
      <Table
        classNames={{
          table: 'rde_select_table',
        }}
        style={{ width: '100%', tableLayout: 'fixed' }}
        borderColor="#C9D3F8">
        <Table.Thead style={{ position: 'sticky', top: 0, zIndex: 1, background: '#fff' }}>
          {customHeaders}
        </Table.Thead>
        <Table.Tbody>
          {rows}
          {currentDocTypeId !== undefined && isNewRowBeingAdded[currentDocTypeId] && (
            <CustomRdeInputRow
              currentDocTypeId={currentDocTypeId}
              customRdes={customRdes}
              setCustomRdes={setCustomRdes}
              isNewRowBeingAdded={isNewRowBeingAdded}
              setIsNewRowBeingAdded={setIsNewRowBeingAdded}
            />
          )}
          {currentDocTypeId &&
            !isNewRowBeingAdded[currentDocTypeId] &&
            RDEOptions &&
            RDEOptions.length > 0 &&
            !loading && (
              <AddNewRow
                setIsNewRowBeingAdded={setIsNewRowBeingAdded}
                currentDocTypeId={currentDocTypeId}
              />
            )}
        </Table.Tbody>
      </Table>
    </div>
  );
};

export default RDESelectionTable;
