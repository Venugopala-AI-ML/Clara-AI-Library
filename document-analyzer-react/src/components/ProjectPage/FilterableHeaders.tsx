import HeaderWithFilter from './HeaderWithFilter';
import { sortType } from '@/utils/sortTable';
import React from 'react';

interface DataRow {
  [key: string]: any;
}
interface Props<T> {
  sortableHeaders: {
    headerName: string;
    sortType: sortType;
    sortKey: string;
    customHeader?: React.ReactNode;
    colSpan?: number;
  }[];
  data: T[];
  setData: React.Dispatch<React.SetStateAction<T[]>>;
  checkboxData?: any[];
}

const FilterableHeaders = <T extends DataRow>({
  sortableHeaders,
  data,
  setData,
  checkboxData,
}: Props<T>): JSX.Element => {
  return (
    <>
      {sortableHeaders.map((header, index) => (
        <HeaderWithFilter
          label={header.headerName}
          sortType={header.sortType}
          sortKey={header.sortKey}
          data={data}
          setData={setData}
          key={index}
          customHeader={header.customHeader}
          colSpan={header.colSpan}
          checkboxData={checkboxData}
        />
      ))}
    </>
  );
};
export default FilterableHeaders;
