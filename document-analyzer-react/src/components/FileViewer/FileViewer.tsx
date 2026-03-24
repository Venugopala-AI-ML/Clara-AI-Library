import { useEffect, useState, useRef, memo } from 'react';
import '../../App.css';
import {
  PdfViewerComponent,
  Toolbar,
  Magnification,
  Navigation,
  LinkAnnotation,
  TextSelection,
  Annotation,
  TextSearch,
  Inject,
  ToolbarItem,
  AnnotationToolbarItem,
} from '@syncfusion/ej2-react-pdfviewer';
import FetchBlob from '../../functions/fetchBlob';
import CoordinateData from '@/models/CoordinateData';
import { useHighLightModeContext } from '../VerificationStation/HighLightModeContext';
import { useSelectionContext } from '../VerificationStation/SelectionContext';
import { useParams } from 'react-router-dom';
import { useDocumentDataContext } from '../VerificationStation/DocumentDataContext';
import { ElementData } from '@/models/RdeData';
import useRdeUpdate from '@/hooks/useRdeUpdate';
import { useNotification } from '../Common/Notifications/NotificationProvider';
import useDocumentVerification from '@/hooks/useDocumentVerification';

const FileViewer = memo(function FileViewer(): JSX.Element {
  const initialAnnotationsAddedRef = useRef<boolean | null>(null);
  const [overwritingRde, setOverwritingRde] = useState<boolean>(false);
  const [hasRdeBeenSelected, setHasRdeBeenSelected] = useState<boolean>(false);
  const [docToLoad, setDocToLoad] = useState<Blob | null>(null);
  const { ProjectID, runID } = useParams();
  const { handleUpdateRde, handleCreateRde } = useRdeUpdate();
  const {
    pdfViewerRef,
    isNewRdeGettingSnipped,
    newDocRdeKey,
    setAddingNewRow,
    setIsNewRdeGettingSnipped,
    initialAnnotationsAdded,
    setInitialAnnotationsAdded,
  } = useHighLightModeContext();
  const isSnipRef = useRef(isNewRdeGettingSnipped);

  const {
    documentCoordinates,
    setDocumentCoordinates,
    documentRdes,
    setDocumentRdes,
    tables,
    setTables,
    isNewRdesLoaded,
  } = useDocumentDataContext();

  const {
    selectedRde,
    setSelectedRde,
    selectedSource,
    setSelectedSource,
    selectedDocumentId,
    setActivePdfBlob,
    activeButton,
    selectedTableCell,
  } = useSelectionContext();

  const { handleDocumentUnverify } = useDocumentVerification();

  const { addNotification } = useNotification();

  useEffect(() => {
    if (!selectedDocumentId || !isNewRdesLoaded) return;
    pdfViewerRef?.current?.textSelection?.clearTextSelection();
    pdfViewerRef?.current?.annotation.clearSelection();
    pdfViewerRef?.current?.annotation.setAnnotationMode('Highlight');
    setInitialAnnotationsAdded(false);
    initialAnnotationsAddedRef.current = false;
    (async () => {
      if (!ProjectID || !runID) return;
      const selectedProjectIdInt = parseInt(ProjectID);
      const selectedRunIdInt = parseInt(runID);
      try {
        const pdfBlob = await FetchBlob(selectedProjectIdInt, selectedRunIdInt, selectedDocumentId);
        setDocToLoad(pdfBlob);
        if (pdfBlob && pdfViewerRef.current) {
          const reader = new FileReader();
          reader.onload = function () {
            const dataUrl = reader.result as string;
            const base64String = dataUrl.split(',')[1];
            pdfViewerRef.current!.load(base64String, '');
          };
          reader.readAsDataURL(pdfBlob);
        }
      } catch (error: any) {
        console.error('Error fetching document:', error);
        const errorMessage = error.message || 'An error occurred while fetching the document.';
        addNotification({
          title: 'Error',
          message: errorMessage,
          type: 'danger',
          sticky: true,
        });
      }
    })();
  }, [isNewRdesLoaded]);

  useEffect(() => {
    isSnipRef.current = isNewRdeGettingSnipped;
  }, [isNewRdeGettingSnipped]);

  useEffect(() => {
    // Keep your ref in sync (if still needed)
    initialAnnotationsAddedRef.current = initialAnnotationsAdded;

    // Bail out early if no annotations to process
    if (!initialAnnotationsAdded) return;

    const instance = pdfViewerRef.current as any;
    if (!instance) return;

    // Pull out your annotation collection safely
    const annotations = instance.annotationCollection ?? [];

    // Build a lookup map of customData -> annotationId
    // so we can do one pass over your data structures.
    const annotationMap = annotations.reduce((acc: Record<string, string>, annotation: any) => {
      if (annotation.customData) {
        acc[annotation.customData] = annotation.annotationId;
      }
      return acc;
    }, {});

    // Handle the "doc" case in one pass:
    if (activeButton === 'doc') {
      setDocumentRdes(prev => {
        const updatedRdes = Object.fromEntries(
          Object.entries(prev).map(([key, rdeValue]) => {
            if (!rdeValue.id) {
              return [key, rdeValue];
            }

            // If annotationMap has a matching ID,
            // update that RDE with the annotationId.
            if (annotationMap[rdeValue.id]) {
              return [key, { ...rdeValue, annotationId: annotationMap[rdeValue.id] }];
            }

            return [key, rdeValue];
          }),
        );
        return updatedRdes;
      });
    }

    // Handle the "table" case in one pass:
    else if (activeButton === 'table') {
      setTables(prevTables => {
        return prevTables.map(tableElem => {
          const updatedRows = tableElem.table.rows.map(row => {
            // Make a shallow copy to mutate safely
            const newRow = { ...row };

            Object.entries(newRow).forEach(([colName, rdeValue]) => {
              if (!rdeValue?.id) return;

              // If there's a match in annotationMap, update
              if (annotationMap[rdeValue.id]) {
                newRow[colName] = {
                  ...rdeValue,
                  annotationId: annotationMap[rdeValue.id],
                };
              }
            });

            return newRow;
          });

          return {
            ...tableElem,
            table: {
              ...tableElem.table,
              rows: updatedRows,
            },
          };
        });
      });
    }
  }, [initialAnnotationsAdded]); // watch relevant dependencies

  useEffect(() => {
    (async () => {
      const instance = pdfViewerRef.current as any;
      if (!instance || !selectedRde) return;
      if (selectedRde?.value?.annotationId && selectedSource === 'table') {
        if (!hasRdeBeenSelected) {
          instance.navigation.goToPage(selectedRde?.value?.coords?.page);
          setTimeout(() => {
            instance.annotation.selectAnnotation(selectedRde.value.annotationId);
          }, 500);
          setHasRdeBeenSelected(true);
          return;
        }
        if (!selectedRde.value.coords) return;
        instance.navigation.goToPage(selectedRde?.value?.coords?.page);
        instance.annotation.selectAnnotation(selectedRde.value.annotationId);
      } else if (
        !selectedRde?.value?.annotationId &&
        selectedSource === 'table' &&
        activeButton === 'table'
      ) {
        pdfViewerRef?.current?.annotation.setAnnotationMode('Highlight');
        setIsNewRdeGettingSnipped(true);
      } else {
        return;
      }
    })();
  }, [selectedRde]);

  useEffect(() => {
    if (!initialAnnotationsAdded) return;
    setInitialAnnotationsAdded(false);
    resetPdf();
  }, [activeButton]);

  const resetPdf = () => {
    const instance = pdfViewerRef.current as any;
    if (!instance) return;

    setSelectedRde(null);
    if (!pdfViewerRef.current) return;
    if (!docToLoad) return;

    const reader = new FileReader();
    reader.onload = () => {
      const dataUrl = reader.result as string;
      const base64String = dataUrl.split(',')[1];

      pdfViewerRef.current!.load(base64String, 'SomeDocName.pdf');
    };

    reader.readAsDataURL(docToLoad);
  };

  const toolBarSettings: {
    toolbarItems: ToolbarItem[];
    annotationToolbarItems: AnnotationToolbarItem[];
  } = {
    toolbarItems: ['MagnificationTool'],
    annotationToolbarItems: [],
  };

  const handleDocumentLoad = () => {
    setSelectedRde(null);
    setInitialAnnotationsAdded(false);
    initialAnnotationsAddedRef.current = false;
    const instance = pdfViewerRef.current as any;
    if (!selectedDocumentId) return;
    if (!instance) return;

    documentCoordinates?.forEach(polygon => {
      addAnnotations(polygon);
    });

    tables.forEach(table =>
      table.table.rows.forEach(row =>
        Object.values(row).forEach(rde => {
          if (!rde.coords) throw new Error(`Coords not found for', ${rde}`);
          addAnnotations(rde.coords);
        }),
      ),
    );

    pdfViewerRef.current?.saveAsBlob().then(blob => {
      setActivePdfBlob(blob);
    });
    setInitialAnnotationsAdded(true);
  };
  const addAnnotations = (coordinates: CoordinateData) => {
    if (pdfViewerRef.current) {
      const instance = pdfViewerRef.current as any;
      instance.annotation.addAnnotation('Highlight', {
        color: '#ffff00',
        annotationSelectorSettings: {
          selectionBorderColor: 'black',
          selectionBorderThickness: 1,
          selectorLineDashArray: [0],
        },
        bounds: [
          {
            x: coordinates.x,
            y: coordinates.y,
            width: coordinates.width,
            height: coordinates.height,
          },
        ],
        pageNumber: coordinates.page,
        customData: coordinates.id,
      });
    }
  };

  const handleAnnotationSelection = (selectedAnn: any) => {
    if (selectedSource === 'table') {
      setSelectedSource(null);
      return;
    }

    if (activeButton === 'doc') {
      const rdeToFind = Object.entries(documentRdes || {}).find(
        ([, rdeValue]) => rdeValue.annotationId === selectedAnn.annotationId,
      );
      if (!rdeToFind) {
        return;
      }

      setSelectedRde({ key: rdeToFind[0], value: rdeToFind[1] });
    } else if (activeButton === 'table') {
      let foundRde: { tableName: string; colName: string; value: ElementData } | null = null;

      for (const tableElem of tables) {
        for (const row of tableElem.table.rows) {
          for (const [colName, cellRde] of Object.entries(row)) {
            if (cellRde.annotationId === selectedAnn.annotationId) {
              foundRde = {
                tableName: tableElem.name,
                colName,
                value: cellRde,
              };
              break;
            }
          }
          if (foundRde) break;
        }
        if (foundRde) break;
      }

      if (!foundRde) {
        return;
      }

      setSelectedRde({
        tableName: foundRde.tableName,
        key: foundRde.colName,
        value: foundRde.value,
      });
    }
  };

  const handleAnnotationRemove = async (args: any) => {
    if (overwritingRde) {
      setOverwritingRde(false);
      return;
    }

    const annotationId = args.annotationId;
    let newSelectedRde: any;
    if (activeButton === 'doc') {
      setDocumentRdes(prev => {
        const updatedRdes = Object.fromEntries(
          Object.entries(prev).map(([key, value]) => {
            if (value.annotationId === annotationId) {
              newSelectedRde = {
                key,
                value: {
                  id: value.id,
                  value: '',
                  annotationId: undefined,
                  coords: undefined,
                },
              };
              return [key, newSelectedRde.value];
            }
            return [key, value];
          }),
        );
        return updatedRdes;
      });

      if (newSelectedRde) {
        setSelectedRde(newSelectedRde);
      }
    } else if (activeButton === 'table') {
      setTables(prevTables =>
        prevTables.map(tableElem => {
          const updatedRows = tableElem.table.rows.map((row, rowIndex) => {
            const newRow = { ...row };
            Object.entries(newRow).forEach(([colName, rdeValue]) => {
              if (rdeValue.annotationId === annotationId) {
                const blankRde = {
                  ...rdeValue,
                  value: '',
                  coords: undefined,
                  annotationId: undefined,
                };
                newRow[colName] = blankRde;

                newSelectedRde = {
                  tableName: tableElem.name,
                  rowIndex,
                  colName,
                  value: blankRde,
                };
              }
            });
            return newRow;
          });

          return {
            ...tableElem,
            table: {
              ...tableElem.table,
              rows: updatedRows,
            },
          };
        }),
      );

      if (newSelectedRde) {
        setSelectedRde({
          key: (newSelectedRde as any).colName,
          value: (newSelectedRde as any).value,
        });
      }
    }
    if (!newSelectedRde) throw new Error('Deleting an annotation re');
    await handleUpdateRde(
      newSelectedRde?.value.id,
      newSelectedRde?.value.value,
      newSelectedRde?.value.coords,
    );
  };

  const removePreviousAnnotation = () => {
    const instance = pdfViewerRef.current as any;
    if (!instance) return;
    if (!selectedRde) {
      console.error('Cant Remove annotation, no rde selected');
      return;
    }
    if (selectedRde.value.value === '') {
      return;
    }
    try {
      instance.annotation.deleteAnnotationById(selectedRde.value.annotationId);
    } catch (e) {
      console.error('ERROR REMOVING INSTEACE', e);
    }
  };

  const overwriteSelectedRdeWithNewAnnotation = async (annotation: any) => {
    const instance = pdfViewerRef.current as any;
    if (!instance) return;
    if (!selectedRde) {
      return;
    }
    setOverwritingRde(true);

    const annotationBounds = annotation.annotationBound[0];
    const pageIndex = annotation.pageIndex;
    const highlightText = annotation.textMarkupContent;
    const newAnnotationId = annotation.annotationId;
    const id = selectedRde.value.id;

    instance.annotationCollection[instance.annotationCollection.length - 1].customData = id;

    const coords = {
      x: annotationBounds.left,
      y: annotationBounds.top,
      height: annotationBounds.height,
      width: annotationBounds.width,
      page: pageIndex,
      id,
    };

    if (!selectedRde.key) throw new Error('No SelectedRde key found');

    try {
      if (activeButton === 'doc') {
        setDocumentRdes(prev => ({
          ...prev,
          [selectedRde.key]: {
            ...prev[selectedRde.key],
            value: highlightText,
            annotationId: newAnnotationId,
            coords,
          },
        }));

        setSelectedRde({
          key: selectedRde.key,
          value: {
            ...selectedRde.value,
            value: highlightText,
            annotationId: newAnnotationId,
            coords,
          },
        });
      } else if (activeButton === 'table') {
        setTables(prevTables =>
          prevTables.map(tableElem => {
            const updatedRows = tableElem.table.rows.map(row => {
              const newRow = { ...row };
              Object.entries(newRow).forEach(([colName, rdeVal]) => {
                if (rdeVal.id === id) {
                  newRow[colName] = {
                    ...rdeVal,
                    value: highlightText,
                    annotationId: newAnnotationId,
                    coords,
                  };
                }
              });
              return newRow;
            });

            return {
              ...tableElem,
              table: {
                ...tableElem.table,
                rows: updatedRows,
              },
            };
          }),
        );

        setSelectedRde({
          key: selectedRde.key,
          value: {
            ...selectedRde.value,
            value: highlightText,
            annotationId: newAnnotationId,
            coords,
          },
        });
      }

      await handleUpdateRde(id, highlightText, coords);
    } catch (error) {
      console.error(error);
      resetPdf();

      addNotification({
        title: 'Error',
        message: 'Failed to update RDE.',
        type: 'danger',
        sticky: true,
      });

      setOverwritingRde(false);
      return;
    }
    setOverwritingRde(false);
  };

  const handleAnnotationAdd = async (args: any) => {
    const instance = pdfViewerRef.current as any;
    if (!initialAnnotationsAddedRef.current || !instance) {
      return;
    }

    if (isSnipRef.current) {
      const annotationBounds = args.annotationBound[0];
      const pageIndex = args.pageIndex;
      const highlightText = args.textMarkupContent;
      const newAnnotationId = args.annotationId;

      const id = Date.now();
      instance.annotationCollection[instance.annotationCollection.length - 1].customData = id;

      const coords = {
        x: annotationBounds.left,
        y: annotationBounds.top,
        height: annotationBounds.height,
        width: annotationBounds.width,
        page: pageIndex + 1,
        id: id,
      };

      if (activeButton === 'doc') {
        setDocumentRdes(prev => ({
          ...prev,
          [newDocRdeKey]: {
            id,
            value: highlightText,
            coords,
            annotationId: newAnnotationId,
          },
        }));

        setSelectedRde({
          key: newDocRdeKey,
          value: { id, value: highlightText, coords, annotationId: newAnnotationId },
        });

        setDocumentCoordinates(prev => [...prev, coords]);
      } else if (activeButton === 'table') {
        setTables(prevTables => {
          if (!selectedTableCell) {
            console.warn('No selected cell found - cannot place new RDE');
            return prevTables;
          }

          const { tableName, rowIndex, colName } = selectedTableCell;

          if (prevTables.length === 0) return prevTables;

          return prevTables.map(table => {
            if (table.name === tableName) {
              if (table.table.rows.length === 0) {
                console.warn('No rows found in the table - cannot place new RDE');
                return table;
              }

              if (rowIndex < 0 || rowIndex > table.table.rows.length) {
                console.warn('Row index out of range - cannot place new RDE');
                return table;
              }

              const targetRow = { ...table.table.rows[rowIndex] };
              targetRow[colName] = {
                id,
                value: highlightText,
                coords,
                annotationId: newAnnotationId,
              };

              const updatedRows = [...table.table.rows];
              updatedRows[rowIndex] = targetRow;
              return {
                ...table,
                table: {
                  ...table.table,
                  rows: updatedRows,
                },
              };
            }
            return table;
          });
        });

        setSelectedRde({
          key: newDocRdeKey,
          value: { id, value: highlightText, coords, annotationId: newAnnotationId },
        });
      }
      let newRde;
      if (selectedTableCell) {
        newRde = {
          tableName: selectedTableCell.tableName,
          row_number: selectedTableCell.rowIndex,
          is_table: true,
          name: selectedTableCell.colName,
          element_id: selectedTableCell.colElementId,
          value: highlightText,
          coord: coords,
          id: id,
        };
      } else {
        newRde = {
          name: newDocRdeKey,
          is_table: false,
          value: highlightText,
          coord: coords,
          id: id,
        };
      }

      try {
        await handleCreateRde([newRde]);
      } catch (error) {
        console.error(error);
        resetPdf();
        return;
      }
      setAddingNewRow(false);
      setIsNewRdeGettingSnipped(false);
      return;
    }

    removePreviousAnnotation();
    await overwriteSelectedRdeWithNewAnnotation(args);
    handleDocumentUnverify();
    try {
      instance.navigation.goToPage(selectedRde?.value.coords?.page);
      instance.annotation.selectAnnotation(args.annotationId);
    } catch (e) {
      console.error('Cant select annotation after overwrite', e);
    }
    setOverwritingRde(false);
  };

  return (
    <>
      <PdfViewerComponent
        id="pdfViewer"
        ref={pdfViewerRef}
        documentLoad={handleDocumentLoad}
        annotationAdd={handleAnnotationAdd}
        annotationRemove={handleAnnotationRemove}
        annotationSelect={handleAnnotationSelection}
        enableThumbnail={false}
        toolbarSettings={toolBarSettings}
        enableAnnotationToolbar={false}
        enableNavigationToolbar={false}
        enableCommentPanel={false}
        enableFreeText={true}
        resourceUrl="https://cdn.syncfusion.com/ej2/28.1.41/dist/ej2-pdfviewer-lib"
        zoomMode="FitToWidth"
        style={{ height: '100%' }}
        highlightSettings={{
          color: '#ffff00',
          opacity: 1,
          author: 'Guest',
          annotationSelectorSettings: {
            selectionBorderColor: '',
            resizerBorderColor: 'black',
            resizerFillColor: '#FF4081',
            resizerSize: 8,
            selectionBorderThickness: 1,
            resizerShape: 'Square',
            selectorLineDashArray: [0],
          },
        }}>
        <Inject
          services={[
            Toolbar,
            Magnification,
            Navigation,
            Annotation,
            LinkAnnotation,
            TextSelection,
            TextSearch,
          ]}
        />
      </PdfViewerComponent>
    </>
  );
});
export default FileViewer;
