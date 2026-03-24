import { Tooltip } from '@mantine/core';

interface VerifiedIconProps {
  status: number;
  isProcessIncomplete: boolean;
}
const VerifiedIcon = ({ status, isProcessIncomplete }: VerifiedIconProps): JSX.Element => {
  if (isProcessIncomplete || typeof status !== 'number' || status < 0 || status > 2) {
    status = 2;
  }

  const statusMap: Record<number, { className: string; symbol: JSX.Element }> = {
    1: {
      className: 'processing_status success',
      symbol: (
        <Tooltip label="Complete">
          <span className="material-symbols-outlined green" style={{ fontSize: '1.25rem' }}>
            task_alt
          </span>
        </Tooltip>
      ),
    },
    0: {
      className: 'processing_status pending',
      symbol: (
        <Tooltip label="In Process">
          <span className="material-symbols-outlined yellow" style={{ fontSize: '1.25rem' }}>
            warning
          </span>
        </Tooltip>
      ),
    },
    2: {
      className: 'processing_status review',

      symbol: (
        <Tooltip label="Not Applicable">
          <span className="na">N / A</span>
        </Tooltip>
      ),
    },
  };

  const { className, symbol } = statusMap[status];

  return (
    <div className={className} style={{ width: '50px' }}>
      {symbol}
    </div>
  );
};

export default VerifiedIcon;
