import { describe, expect, test } from 'vitest';
import handleSelectRow from '../utils/RdeSelection';
import SelectedRdeMap from '@/models/SelectedRdeMap';

describe('handleSelectRow: Updates SelectedRdeMap based on row selection or deselection', () => {
  test('adds selected rde to empty selected_rdes for a given doctype', () => {
    const rdeId = 685;
    const checked = false;
    const currentDocTypeId = 25;
    const rdeMap: SelectedRdeMap[] = [
      { document_type: 25, selected_rdes: [], selected_custom_rdes: [] },
    ];
    const updatedMap = handleSelectRow(rdeId, checked, rdeMap, currentDocTypeId);

    expect(updatedMap).toEqual([
      { document_type: 25, selected_rdes: [685], selected_custom_rdes: [] },
    ]);
  });
  test('adds custom RDE to empty selected_custom_rdes for a given document type', () => {
    const rdeId = { name: 'testrde', desc: 'for testing' };
    const checked = false;
    const currentDocTypeId = 25;
    const rdeMap: SelectedRdeMap[] = [
      { document_type: 25, selected_rdes: [], selected_custom_rdes: [] },
    ];
    const updatedMap = handleSelectRow(rdeId, checked, rdeMap, currentDocTypeId);

    expect(updatedMap).toEqual([
      {
        document_type: 25,
        selected_rdes: [],
        selected_custom_rdes: [{ name: 'testrde', desc: 'for testing' }],
      },
    ]);
  });
  test('removes regular RDE from selected_rdes', () => {
    const rdeId = 500;
    const checked = true;
    const currentDocTypeId = 25;
    const rdeMap: SelectedRdeMap[] = [
      { document_type: 25, selected_rdes: [500], selected_custom_rdes: [] },
    ];
    const updatedMap = handleSelectRow(rdeId, checked, rdeMap, currentDocTypeId);

    expect(updatedMap).toEqual([
      {
        document_type: 25,
        selected_rdes: [],
        selected_custom_rdes: [],
      },
    ]);
  });
  test('removes custom RDE from selected_custom_rdes', () => {
    const rdeId = { name: 'testrde', desc: 'for testing' };
    const checked = true;
    const currentDocTypeId = 25;
    const rdeMap: SelectedRdeMap[] = [
      {
        document_type: 25,
        selected_rdes: [],
        selected_custom_rdes: [{ name: 'testrde', desc: 'for testing' }],
      },
    ];
    const updatedMap = handleSelectRow(rdeId, checked, rdeMap, currentDocTypeId);

    expect(updatedMap).toEqual([
      {
        document_type: 25,
        selected_rdes: [],
        selected_custom_rdes: [],
      },
    ]);
  });
});
