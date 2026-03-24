import { PdfViewerComponent } from '@syncfusion/ej2-react-pdfviewer';
import React, { createContext, ReactNode, useContext, useRef, useState } from 'react';

interface ContextProps {
  pdfViewerRef: React.MutableRefObject<PdfViewerComponent | null>;
  isNewRdeGettingSnipped: boolean;
  setIsNewRdeGettingSnipped: React.Dispatch<React.SetStateAction<boolean>>;
  newDocRdeKey: string;
  setNewDocRdeKey: React.Dispatch<React.SetStateAction<string>>;
  addingNewRow: boolean;
  setAddingNewRow: React.Dispatch<React.SetStateAction<boolean>>;
  initialAnnotationsAdded: boolean;
  setInitialAnnotationsAdded: React.Dispatch<React.SetStateAction<boolean>>;
}
const HighLightModeContext = createContext<ContextProps | undefined>(undefined);

export const useHighLightModeContext = (): ContextProps => {
  const context = useContext(HighLightModeContext);
  if (!context) {
    throw new Error('useHighLightModeContext must be used within a HighlightContextProvider');
  }
  return context;
};

export const HighlightModeProvider = ({ children }: { children: ReactNode }): JSX.Element => {
  const pdfViewerRef = useRef<PdfViewerComponent | null>(null);
  const [isNewRdeGettingSnipped, setIsNewRdeGettingSnipped] = useState<boolean>(false);
  const [newDocRdeKey, setNewDocRdeKey] = useState<string>('');
  const [addingNewRow, setAddingNewRow] = useState<boolean>(false);
  const [initialAnnotationsAdded, setInitialAnnotationsAdded] = useState(false);

  return (
    <HighLightModeContext.Provider
      value={{
        pdfViewerRef,
        isNewRdeGettingSnipped,
        setIsNewRdeGettingSnipped,
        newDocRdeKey,
        setNewDocRdeKey,
        addingNewRow,
        setAddingNewRow,
        initialAnnotationsAdded,
        setInitialAnnotationsAdded,
      }}>
      {children}
    </HighLightModeContext.Provider>
  );
};
