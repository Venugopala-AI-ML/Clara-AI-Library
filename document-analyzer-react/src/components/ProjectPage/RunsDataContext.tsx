import RunData from '@/models/RunData';
import { createContext, useContext, useState, ReactNode } from 'react';
import { useLoaderData } from 'react-router-dom';

// Define the shape of the context
interface RunsDataContextType {
  loadedRuns: RunData[];
  runs: RunData[];
  setRuns: React.Dispatch<React.SetStateAction<RunData[]>>;
}

const RunsDataContext = createContext<RunsDataContextType | undefined>(undefined);

export const useRunsDataContext = (): RunsDataContextType => {
  const context = useContext(RunsDataContext);
  if (!context) {
    throw new Error('useRunsDataContext must be used within a RunModalProvider');
  }
  return context;
};

export const RunsDataProvider = ({ children }: { children: ReactNode }): JSX.Element => {
  const loadedRuns = useLoaderData() as RunData[];
  const [runs, setRuns] = useState<RunData[]>(loadedRuns as RunData[]); // Use loaded data as the initial state
  return (
    <RunsDataContext.Provider value={{ runs, setRuns, loadedRuns }}>
      {children}
    </RunsDataContext.Provider>
  );
};
