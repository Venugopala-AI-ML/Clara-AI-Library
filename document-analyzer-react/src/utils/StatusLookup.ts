const statuses: { [key: number]: string } = {
  1: 'In Queue',
  2: 'Pending',
  3: 'In Progress',
  4: 'Completed',
  5: 'Aborted',
  6: 'Retrying',
};

export const statusPriority: { [key: number]: number } = {
  4: 3,
  3: 2,
  2: 2,
  1: 2,
  5: 1,
  6: 1,
  0: 0,
};

export default function StatusLookup(statusId: number): string {
  const status = statuses[statusId];
  return status ? status : 'unknown status';
}
