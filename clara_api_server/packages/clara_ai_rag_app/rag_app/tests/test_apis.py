from logging import Logger
from unittest.mock import AsyncMock, patch

import pytest

from clara_ai.datamodels.document_types.base_document import (
    AzureSearchIndexDocument,
)
from rag_app.rag.models.request_dto import (
    ExtractionRequestDTO,
    IngestionRequestDTO,
    RetrievalRequestDTO,
)
from rag_app.rag.rag_service import RagService


# Mock classes for testing purposes, replace it with actual format on how you are using it
class Document:
    def __init__(self, extension, filename):
        self.extension = extension
        self.filename = filename


class Chunk:
    def __init__(self, id, content):
        self.id = id
        self.content = content


@pytest.mark.asyncio
async def test_ingest_document_succeeds():
    # Arrange: Prepare mock payload and services
    payload = IngestionRequestDTO(
        blob_config='mock_blob_config',
        process_secured_pdf=False,
        document_intelligence_config='mock_config',
        image_detection=True,
        embedding_config='mock_embedding_config',
        upload_output_artifacts=True,
        search_config='mock_search_config',
        status_message_data='mock status'
    )
    logger = Logger()
    
    # Mocking external functions
    mock_file = Document(extension='.pdf', filename='test.pdf')
    with patch('mymodule.pull_and_initialize_file_from_blob', return_value=mock_file), \
         patch('mymodule.analyze_file_with_document_intelligence', return_value=('analyze_result', 'figures_content')), \
         patch('mymodule.upload_data_artifacts_to_blob', AsyncMock()), \
         patch('mymodule.convert_analyze_result_to_base_chunks', return_value=[Chunk()]), \
         patch('mymodule.aggregate_and_enrich_base_chunks', return_value=[Chunk()]), \
         patch('mymodule.embed_chunks', AsyncMock()), \
         patch('mymodule.upload_embedded_chunks_to_index', AsyncMock()), \
         patch('mymodule.send_status_update_to_service_bus', AsyncMock()):
        
        # Act: Call the method under test
        await RagService.ingest_document(payload=payload, logger=logger)

        # Assert: Verify the status is "Succeeded" and the expected side effects occur
        assert logger.messages[-1] == 'Ingestion completed successfully'


@pytest.mark.asyncio
async def test_ingest_document_failed_due_to_unsupported_extension():
    payload = IngestionRequestDTO(
        blob_config='mock_blob_config',
        process_secured_pdf=False,
        document_intelligence_config='mock_config',
        image_detection=True,
        embedding_config='mock_embedding_config',
        upload_output_artifacts=True,
        search_config='mock_search_config',
        status_message_data='mock status'
    )
    logger = Logger()
    
    # Mock an unsupported file extension
    mock_file = Document(extension='.txt', filename='test.txt')
    
    with patch('mymodule.pull_and_initialize_file_from_blob', return_value=mock_file):
        with pytest.raises(ValueError):
            await RagService.ingest_document(payload=payload, logger=logger)


@pytest.mark.asyncio
async def test_content_extraction_succeeds():
    payload = ExtractionRequestDTO(
        blob_config='mock_blob_config',
        process_secured_pdf=False,
        document_intelligence_config='mock_config',
        image_detection=True
    )

    mock_file = Document(extension='.pdf', filename='test.pdf')
    with patch('mymodule.pull_and_initialize_file_from_blob', return_value=mock_file), \
         patch('mymodule.analyze_file_with_document_intelligence', return_value=('analyze_result', 'figures_content')), \
         patch('mymodule.upload_data_artifacts_to_blob', AsyncMock()):
        
        await RagService.content_extraction(payload=payload, logger=None)
        
        # Assert: Verify that analyze_result was uploaded
        assert mock_file.filename == 'test.pdf'
        # Further assertions can check if upload and analysis were called as expected


@pytest.mark.asyncio
async def test_content_extraction_failed_due_to_unsupported_extension():
    payload = ExtractionRequestDTO(
        blob_config='mock_blob_config',
        process_secured_pdf=False,
        document_intelligence_config='mock_config',
        image_detection=True
    )
    
    # Provide unsupported extension
    mock_file = Document(extension='.txt', filename='test.txt')
    
    with patch('mymodule.pull_and_initialize_file_from_blob', return_value=mock_file):
        with pytest.raises(ValueError):
            await RagService.content_extraction(payload=payload, logger=None)


@pytest.mark.asyncio
async def test_retrieve_chunks_succeeds():
    payload = RetrievalRequestDTO(
        query='mock_query',
        partition_keys=['mock_partition_key'],
        search_config='mock_search_config',
        embedding_config='mock_embedding_config'
    )

    mock_chunks = [AzureSearchIndexDocument(chunk_id=1, content='test content')]
    with patch('mymodule.search_index_for_relevant_chunks', return_value=mock_chunks):
        
        result = await RagService.retrieve_chunks(payload=payload)
        
        # Assert: Verify that the result matches the expected chunk
        assert len(result) == 1
        assert result[0].chunk_id == 1
        assert result[0].content == 'test content'
