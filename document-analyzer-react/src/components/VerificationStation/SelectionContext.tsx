import { ElementData } from '@/models/RdeData';
import React, { createContext, useContext, useState } from 'react';
import DocumentTypeData from '@/models/DocumentTypeData';

interface SelectionContextProps {
  selectedRde: { tableName?: string; key: string; value: ElementData } | null;
  setSelectedRde: React.Dispatch<
    React.SetStateAction<{ tableName?: string; key: string; value: ElementData } | null>
  >;
  selectedSource: 'pdf' | 'table' | null;
  setSelectedSource: React.Dispatch<React.SetStateAction<'pdf' | 'table' | null>>;
  selectedDocumentId: number | null;
  setSelectedDocumentId: React.Dispatch<React.SetStateAction<number | null>>;
  selectedDocType: DocumentTypeData | null;
  setSelectedDocType: React.Dispatch<React.SetStateAction<DocumentTypeData | null>>;
  activeDocumentName: string | null;
  setActiveDocumentName: React.Dispatch<React.SetStateAction<string | null>>;
  activeTable: string;
  setActiveTable: React.Dispatch<React.SetStateAction<string>>;
  activePdfBlob: Blob | null;
  setActivePdfBlob: React.Dispatch<React.SetStateAction<Blob | null>>;
  selectedDocumentVerification: boolean;
  setSelectedDocumentVerification: React.Dispatch<React.SetStateAction<boolean>>;
  selectedDocumentProcessingStatus: number;
  setSelectedDocumentProcessingStatus: React.Dispatch<React.SetStateAction<number>>;
  activeButton: 'doc' | 'table';
  setActiveButton: React.Dispatch<React.SetStateAction<'doc' | 'table'>>;
  selectedTableCell: {
    tableName: string;
    rowIndex: number;
    colName: string;
    colElementId: number;
  } | null;
  setSelectedTableCell: React.Dispatch<
    React.SetStateAction<{
      tableName: string;
      rowIndex: number;
      colName: string;
      colElementId: number;
    } | null>
  >;
  isAllDocsVerified: boolean;
  setIsAllDocsVerified: React.Dispatch<React.SetStateAction<boolean>>;
  isVerifying: boolean;
  setIsVerifying: React.Dispatch<React.SetStateAction<boolean>>;
}

const SelectionContext = createContext<SelectionContextProps | undefined>(undefined);

export const useSelectionContext = (): SelectionContextProps => {
  const context = useContext(SelectionContext);
  if (!context) {
    throw new Error('useSelectionContext must be used within a SelectionProvider');
  }
  return context;
};

export const SelectionProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [activeButton, setActiveButton] = useState<'doc' | 'table'>('doc');
  const [selectedRde, setSelectedRde] = useState<{
    tableName?: string;
    key: string;
    value: ElementData;
  } | null>(null);
  const [selectedSource, setSelectedSource] = useState<'pdf' | 'table' | null>(null);
  const [selectedDocumentId, setSelectedDocumentId] = useState<number | null>(null);
  const [selectedDocType, setSelectedDocType] = useState<DocumentTypeData | null>(null);
  const [activeDocumentName, setActiveDocumentName] = useState<string | null>(null);
  const [activeTable, setActiveTable] = useState<string>('doc');
  const [activePdfBlob, setActivePdfBlob] = useState<Blob | null>(null);
  const [selectedDocumentVerification, setSelectedDocumentVerification] = useState<boolean>(false);
  const [selectedDocumentProcessingStatus, setSelectedDocumentProcessingStatus] =
    useState<number>(0);
  const [selectedTableCell, setSelectedTableCell] = useState<{
    tableName: string;
    rowIndex: number;
    colName: string;
    colElementId: number;
  } | null>(null);
  const [isAllDocsVerified, setIsAllDocsVerified] = useState<boolean>(false);
  const [isVerifying, setIsVerifying] = useState<boolean>(false);

  return (
    <SelectionContext.Provider
      value={{
        activeButton,
        setActiveButton,
        selectedRde,
        setSelectedRde,
        selectedSource,
        setSelectedSource,
        selectedDocumentId,
        setSelectedDocumentId,
        selectedDocType,
        setSelectedDocType,
        activeDocumentName,
        setActiveDocumentName,
        activeTable,
        setActiveTable,
        activePdfBlob,
        setActivePdfBlob,
        selectedDocumentVerification,
        setSelectedDocumentVerification,
        selectedDocumentProcessingStatus,
        setSelectedDocumentProcessingStatus,
        selectedTableCell,
        setSelectedTableCell,
        isAllDocsVerified,
        setIsAllDocsVerified,
        isVerifying,
        setIsVerifying,
      }}>
      {children}
    </SelectionContext.Provider>
  );
};
