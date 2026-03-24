import { Loader } from '@mantine/core';
import { useState } from 'react';

// eslint-disable-next-line @typescript-eslint/explicit-module-boundary-types
const CustomAGCellEditor = (params: any) => {
  const [value, setValue] = useState(params.value || '');
  const [loading, setIsLoading] = useState<boolean>(false);

  const handleChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    const newValue = event.target.value;
    setValue(newValue);
    params.debouncedSaveRde({
      colDef: params.colDef,
      data: params.data,
      value: newValue,
      node: params.node,
      setLoading: setIsLoading, // Pass the loading state updater
    });
  };

  return (
    <div style={{ width: '100%', height: 'inherit', display: 'flex', alignItems: 'center' }}>
      <input
        type="text"
        value={value}
        onChange={handleChange}
        style={{
          width: '100%',
          height: '100%',
          border: 'none',
          outline: 'none',
          padding: '0 15px',
          boxSizing: 'border-box',
          fontFamily: 'inherit',
          fontSize: 'inherit',
          backgroundColor: 'inherit',
        }}
      />
      {loading && <Loader size="sm" style={{ marginRight: '0.5rem' }} />}
    </div>
  );
};
export default CustomAGCellEditor;
