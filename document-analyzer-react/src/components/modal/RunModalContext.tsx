import { createContext, useContext, useState, ReactNode } from 'react';
import DocumentTypeData from '@/models/DocumentTypeData';
import SelectedRdeMap from '@/models/SelectedRdeMap';
import FileDocumentTypeData from '@/models/FileDocumentTypeMap';
import ConfigData from '@/models/ConfigData';
import { defaultConfig } from '@/models/ConfigData';

// Define the shape of the context
interface RunModalContextType {
  currentPage: number;
  setCurrentPage: React.Dispatch<React.SetStateAction<number>>;
  selectedDocumentTypes: DocumentTypeData[];
  setSelectedDocumentTypes: React.Dispatch<React.SetStateAction<DocumentTypeData[]>>;
  selectedRdeMap: SelectedRdeMap[];
  setSelectedRdeMap: React.Dispatch<React.SetStateAction<SelectedRdeMap[]>>;
  fileDocumentTypeMap: FileDocumentTypeData[];
  setFileDocumentTypeMap: React.Dispatch<React.SetStateAction<FileDocumentTypeData[]>>;
  runsTableRows: {
    runName?: string;
    runOperation?: string;
    runDesc?: string;
  };
  setRunsTableRows: React.Dispatch<
    React.SetStateAction<{ runName?: string; runOperation?: string; runDesc?: string }>
  >;
  resetModalState: () => void;
  isPage1Validated: { runName: boolean; runOperation: boolean };
  setIsPage1Validated: React.Dispatch<
    React.SetStateAction<{ runName: boolean; runOperation: boolean }>
  >;
  config: ConfigData;
  setConfig: React.Dispatch<React.SetStateAction<ConfigData>>;
}

const RunModalContext = createContext<RunModalContextType | undefined>(undefined);

export const useRunModalContext = (): RunModalContextType => {
  const context = useContext(RunModalContext);
  if (!context) {
    throw new Error('useRunModalContext must be used within a RunModalProvider');
  }
  return context;
};

export const RunModalProvider = ({ children }: { children: ReactNode }): JSX.Element => {
  const [currentPage, setCurrentPage] = useState(1);
  const [selectedDocumentTypes, setSelectedDocumentTypes] = useState<DocumentTypeData[]>([]);
  const [selectedRdeMap, setSelectedRdeMap] = useState<SelectedRdeMap[]>([]);
  const [config, setConfig] = useState<ConfigData>(defaultConfig);
  const [fileDocumentTypeMap, setFileDocumentTypeMap] = useState<FileDocumentTypeData[]>([]);
  const [runsTableRows, setRunsTableRows] = useState<{
    runName?: string;
    runOperation?: string;
    runDesc?: string;
  }>({
    runName: '',
    runOperation: '',
    runDesc: '',
  });

  const resetModalState = () => {
    setCurrentPage(1);
    setSelectedDocumentTypes([]);
    setSelectedRdeMap([]);
    setFileDocumentTypeMap([]);
    setIsPage1Validated({ runName: false, runOperation: false });
    setRunsTableRows({ runName: '', runOperation: '', runDesc: '' });
  };
  const [isPage1Validated, setIsPage1Validated] = useState<{
    runName: boolean;
    runOperation: boolean;
  }>({ runName: false, runOperation: false });

  return (
    <RunModalContext.Provider
      value={{
        currentPage,
        setCurrentPage,
        selectedDocumentTypes,
        setSelectedDocumentTypes,
        selectedRdeMap,
        setSelectedRdeMap,
        fileDocumentTypeMap,
        setFileDocumentTypeMap,
        runsTableRows,
        setRunsTableRows,
        resetModalState,
        isPage1Validated,
        setIsPage1Validated,
        config,
        setConfig,
      }}>
      {children}
    </RunModalContext.Provider>
  );
};
