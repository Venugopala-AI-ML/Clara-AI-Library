import {
  stringComparator,
  numberComparator,
  dateComparator,
  booleanComparator,
  statusComparator,
} from '@/utils/comparator';

export type sortType = 'string' | 'date' | 'number' | 'bool' | 'status';
export type sortDirection = 'asc' | 'desc';

const comparatorMap: Record<sortType, (a: any, b: any) => number> = {
  string: stringComparator,
  number: numberComparator,
  bool: booleanComparator,
  date: dateComparator,
  status: statusComparator,
};

/**
 * Utility to get the value at a nested key path within an object.
 *
 * @param obj The object to access
 * @param path The nested path (e.g., 'nested.property.name')
 * @returns The value at the specified path or undefined if it doesn't exist
 */
const getNestedValue = (obj: any, path: string): any => {
  return path.split('.').reduce((value, key) => value?.[key], obj);
};

/**
 * Generic table sorting function.
 *
 * @param data The data to sort
 * @param sortType The type of the column header that we're sorting
 * @param sortKey The property of the object that relates to the column header (supports nested keys, e.g., 'nested.property.name')
 * @param direction Direction of the sort, either ascending or descending
 * @param customComparator (Optional) A custom comparator function for specific sorting needs
 * @returns A sorted array
 */
const sortTable = <T extends Record<string, any>>(
  data: T[],
  sortType: sortType,
  sortKey: string,
  direction: sortDirection,
  customComparator?: (a: T, b: T) => number,
): T[] => {
  if (customComparator) {
    const directionAwareComparator = (a: T, b: T) => {
      const result = customComparator(a, b);
      return direction === 'asc' ? result : -result;
    };
    const sortedData = [...data].sort(directionAwareComparator);
    return sortedData;
  }

  const baseComparator = comparatorMap[sortType];
  const comparator = (a: T, b: T) => {
    const aValue = getNestedValue(a, sortKey);
    const bValue = getNestedValue(b, sortKey);

    const result = baseComparator(aValue, bValue);
    return direction === 'asc' ? result : -result;
  };

  const sortedData = [...data].sort(comparator);

  return sortedData;
};

export default sortTable;
