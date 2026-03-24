import { Tooltip } from '@mantine/core';
import React from 'react';

interface Props {
  text: string | null;
  style?: React.CSSProperties;
}
const InfoIcon = ({ text, style }: Props): JSX.Element => {
  const defaultStyles: React.CSSProperties = {
    display: 'flex',
    alignItems: 'center',
  };
  const mergedStyles = { ...defaultStyles, ...style };
  return (
    <div style={mergedStyles}>
      <Tooltip label={`Description: ${text ?? ''}`} multiline>
        <span
          className="material-symbols-outlined"
          style={{ color: '#666666', fontSize: '1.25rem' }}>
          info
        </span>
      </Tooltip>
    </div>
  );
};

export default InfoIcon;
