import { Tooltip } from '@mantine/core';

interface StatusIconProps {
  status: number;
}
const StatusIcon = ({ status }: StatusIconProps): JSX.Element => {
  if (typeof status !== 'number' || status < 1 || status > 6) {
    status = 0;
  }

  const statusMap: Record<number, { className: string; symbol: JSX.Element }> = {
    4: {
      className: 'processing_status success',
      symbol: (
        <Tooltip label="Complete">
          <span className="material-symbols-outlined green" style={{ fontSize: '1.25rem' }}>
            task_alt
          </span>
        </Tooltip>
      ),
    },
    3: {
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
      className: 'processing_status pending',
      symbol: (
        <Tooltip label="In Process">
          <span className="material-symbols-outlined yellow" style={{ fontSize: '1.25rem' }}>
            warning
          </span>
        </Tooltip>
      ),
    },
    1: {
      className: 'processing_status pending',
      symbol: (
        <Tooltip label="In Process">
          <span className="material-symbols-outlined yellow" style={{ fontSize: '1.25rem' }}>
            warning
          </span>
        </Tooltip>
      ),
    },
    5: {
      className: 'processing_status failed',
      symbol: (
        <Tooltip label="Error">
          <span className="material-symbols-outlined red" style={{ fontSize: '1.25rem' }}>
            cancel
          </span>
        </Tooltip>
      ),
    },
    0: {
      className: 'processing_status failed',
      symbol: (
        <Tooltip label="Error">
          <span className="material-symbols-outlined red" style={{ fontSize: '1.25rem' }}>
            cancel
          </span>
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

export default StatusIcon;
