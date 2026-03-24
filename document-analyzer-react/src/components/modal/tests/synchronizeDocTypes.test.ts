import { describe, expect, test } from 'vitest';
import DocumentTypeData from '@/models/DocumentTypeData';
import FileDocumentTypeData from '@/models/FileDocumentTypeMap';
import SelectedRdeMap from '@/models/SelectedRdeMap';
import synchronizeDataWithSelectedDocTypes from '../utils/synchronizeDocTypes';

describe('takes an array and synchronizes two other arrays on their doctypes', () => {
  test('takes an array an initializes missing doc types in two other arrays when new doctype is added', () => {
    const docTypes: DocumentTypeData[] = [{ id: 5, name: 'invoice' }];
    const rdeMap: SelectedRdeMap[] = [];
    const fileMap: FileDocumentTypeData[] = [];

    const { updatedRdeMap } = synchronizeDataWithSelectedDocTypes(docTypes, rdeMap, fileMap);

    expect(updatedRdeMap).toEqual([
      { document_type: 5, selected_rdes: [], selected_custom_rdes: [] },
    ]);
  });
  test('takes an array and filters out other two arrays when doctype is removed', () => {
    const docTypes: DocumentTypeData[] = [{ id: 5, name: 'invoice' }];
    const rdeMap: SelectedRdeMap[] = [
      { document_type: 5, selected_rdes: [235], selected_custom_rdes: [] },
      { document_type: 6, selected_rdes: [], selected_custom_rdes: [] },
    ];
    const fileMap: FileDocumentTypeData[] = [
      { fileName: 'test', document_type: 'test', document_type_id: 5, file: 'sup' as any },
      { fileName: 'test', document_type: 'test', document_type_id: 7, file: 'sup' as any },
    ];
    const { updatedRdeMap, updatedFileDocumentTypeMap } = synchronizeDataWithSelectedDocTypes(
      docTypes,
      rdeMap,
      fileMap,
    );

    expect(updatedRdeMap).toEqual([
      { document_type: 5, selected_rdes: [235], selected_custom_rdes: [] },
    ]);
    expect(updatedFileDocumentTypeMap).toEqual([
      { fileName: 'test', document_type: 'test', document_type_id: 5, file: 'sup' as any },
    ]);
  });
  test('gracefully handles undefined or null inputs', () => {
    const docTypes: DocumentTypeData[] = [];
    const rdeMap: SelectedRdeMap[] = [];
    const fileMap: FileDocumentTypeData[] = [];

    const { updatedRdeMap, updatedFileDocumentTypeMap } = synchronizeDataWithSelectedDocTypes(
      docTypes,
      rdeMap,
      fileMap,
    );

    expect(updatedRdeMap).toEqual([]);
    expect(updatedFileDocumentTypeMap).toEqual([]);
  });

  test('does not overwrite existing data for an existing document type', () => {
    const docTypes: DocumentTypeData[] = [{ id: 5, name: 'invoice' }];
    const rdeMap: SelectedRdeMap[] = [
      {
        document_type: 5,
        selected_rdes: [235],
        selected_custom_rdes: [{ name: '1', desc: 'custom' }],
      },
    ];
    const fileMap: FileDocumentTypeData[] = [
      { fileName: 'test', document_type: 'invoice', document_type_id: 5, file: 'sup' as any },
    ];

    const { updatedRdeMap, updatedFileDocumentTypeMap } = synchronizeDataWithSelectedDocTypes(
      docTypes,
      rdeMap,
      fileMap,
    );

    expect(updatedRdeMap).toEqual([
      {
        document_type: 5,
        selected_rdes: [235],
        selected_custom_rdes: [{ name: '1', desc: 'custom' }],
      },
    ]);
    expect(updatedFileDocumentTypeMap).toEqual([
      { fileName: 'test', document_type: 'invoice', document_type_id: 5, file: 'sup' as any },
    ]);
  });

  test('makes no changes when all document types are already synchronized', () => {
    const docTypes: DocumentTypeData[] = [{ id: 5, name: 'invoice' }];
    const rdeMap: SelectedRdeMap[] = [
      { document_type: 5, selected_rdes: [235], selected_custom_rdes: [] },
    ];
    const fileMap: FileDocumentTypeData[] = [
      { fileName: 'test', document_type: 'invoice', document_type_id: 5, file: 'sup' as any },
    ];

    const { updatedRdeMap, updatedFileDocumentTypeMap } = synchronizeDataWithSelectedDocTypes(
      docTypes,
      rdeMap,
      fileMap,
    );

    expect(updatedRdeMap).toEqual(rdeMap);
    expect(updatedFileDocumentTypeMap).toEqual(fileMap);
  });
});
