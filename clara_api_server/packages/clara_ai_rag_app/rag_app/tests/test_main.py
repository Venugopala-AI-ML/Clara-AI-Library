import os
import tempfile
from unittest.mock import patch

import pytest
import ray

# Assuming these are the correct imports based on your implementation
# Import the correct methods based on your provided list
from clara_ai.azure.service_bus_status import AsyncServiceBusSender
from clara_ai.datamodels.document_types.base_document import (
    assign_ids_to_documents,
)
from rag_app.rag.functions.content_extraction import (
    content_extraction,
)
from rag_app.rag.functions.delete_document import (
    delete_indexed_documents,
)
from rag_app.rag.functions.ingest_document import ingest_document
from rag_app.rag.functions.retrieve_chunks import retrieve_chunks
from rag_app.rag.rag_service import RagService
from rag_app.rag_engine.chunking.core.api_functions import (
    aggregate_and_enrich_base_chunks,
)
from rag_app.rag_engine.chunking.core.chunking_processes import (
    aggregate_paragraph_chunks,
    apply_enrichment_to_chunks,
)
from rag_app.rag_engine.embedding.core.api_functions import (
    embed_chunks,
    process_images_and_generate_embeddings,
    update_image_chunks,
)
from rag_app.rag_engine.extraction.core.api_functions import (
    analyze_file_with_document_intelligence,
    convert_analyze_result_to_base_chunks,
    convert_markdown_pages_to_base_chunks,
    extract_file_content_to_markdown,
)
from rag_app.rag_engine.indexing.core.api_functions import (
    delete_documents_from_index,
    upload_embedded_chunks_to_index,
)
from rag_app.rag_engine.retrieval.core.api_functions import (
    async_get_embed_for_string,
    search_index_for_relevant_chunks,
)
from rag_app.rag_engine.shared.core.api_functions import (
    pull_and_initialize_file_from_blob,
    upload_data_artifacts_to_blob,
)

# ------ Fixtures ------


@pytest.fixture
def sample_pdf_file():
    """Fixture to create a temporary PDF file for testing."""
    with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as temp_file:
        temp_file.write(b'%PDF-1.4\nSample PDF content')
        temp_path = temp_file.name
    
    yield temp_path
    
    # Cleanup after test
    if os.path.exists(temp_path):
        os.remove(temp_path)


@pytest.fixture
def sample_text_content():
    """Fixture for sample extracted text content."""
    return """
    This is a sample document content.
    It contains multiple paragraphs and information.
    
    This is the second paragraph with more sample text.
    We will use this for testing chunking functionality.
    """


@pytest.fixture
def sample_chunks():
    """Fixture for sample chunks after text is processed."""
    return [
        "This is a sample document content. It contains multiple paragraphs and information.",
        "This is the second paragraph with more sample text. We will use this for testing chunking functionality."
    ]


@pytest.fixture
def sample_vector_data():
    """Fixture for sample vector data after indexing."""
    return {
        "chunks": [
            "This is a sample document content. It contains multiple paragraphs and information.",
            "This is the second paragraph with more sample text. We will use this for testing chunking functionality."
        ],
        "vectors": [
            [0.1, 0.2, 0.3, 0.4],
            [0.5, 0.6, 0.7, 0.8]
        ],
        "metadata": {
            "filename": "sample.pdf",
            "page_count": 1,
            "created_at": "2025-03-03T12:00:00Z"
        }
    }


@pytest.fixture
def sample_search_query():
    """Fixture for sample search query."""
    return "sample information"


@pytest.fixture
def sample_search_results():
    """Fixture for sample search results."""
    return [
        {
            "chunk": "This is a sample document content. It contains multiple paragraphs and information.",
            "score": 0.92,
            "metadata": {
                "filename": "sample.pdf",
                "page": 1
            }
        },
        {
            "chunk": "This is the second paragraph with more sample text. We will use this for testing chunking functionality.",
            "score": 0.78,
            "metadata": {
                "filename": "sample.pdf",
                "page": 1
            }
        }
    ]

# ------ Methods Tests ------


class TestRagService:
    """Tests for the RagService methods."""
    
    # ----- aggregate_and_enrich_base_chunks -----
    @patch("rag_app.rag.rag_service.aggregate_and_enrich_base_chunks")
    def test_aggregate_and_enrich_base_chunks(self, mock_aggregate):
        """Test for aggregate_and_enrich_base_chunks function."""
        # Arrange
        mock_aggregate.return_value = {
            "status": "success",
            "enriched_chunks": [
                "This is enriched chunk 1.",
                "This is enriched chunk 2."
            ]
        }
        
        # Act
        result = aggregate_and_enrich_base_chunks.remote(["chunk1", "chunk2"])
        
        # Assert
        assert result["status"] == "success"
        assert len(result["enriched_chunks"]) == 2
        mock_aggregate.assert_called_once_with(["chunk1", "chunk2"])

    # ----- process_images_and_generate_embeddings -----
    @patch("rag_app.rag.rag_service.process_images_and_generate_embeddings")
    def test_process_images_and_generate_embeddings(self, mock_process):
        """Test for process_images_and_generate_embeddings function."""
        # Arrange
        mock_process.return_value = {
            "status": "success",
            "embeddings": [
                [0.1, 0.2, 0.3, 0.4],
                [0.5, 0.6, 0.7, 0.8]
            ]
        }
        
        # Act
        result = process_images_and_generate_embeddings("sample_image.png")
        
        # Assert
        assert result["status"] == "success"
        assert len(result["embeddings"]) == 2
        mock_process.assert_called_once_with("sample_image.png")
    
    # ----- upload_data_artifacts_to_blob -----
    @patch("rag_app.rag.rag_service.upload_data_artifacts_to_blob")
    def test_upload_data_artifacts_to_blob(self, mock_upload):
        """Test for upload_data_artifacts_to_blob function."""
        # Arrange
        mock_upload.return_value = {
            "status": "success",
            "url": "https://example.blob/storage/test_data"
        }
        
        # Act
        result = upload_data_artifacts_to_blob("test_data.zip")
        
        # Assert
        assert result["status"] == "success"
        assert "url" in result
        mock_upload.assert_called_once_with("test_data.zip")
    
    # ----- embed_chunks -----
    @patch("rag_app.rag.rag_service.embed_chunks")
    def test_embed_chunks(self, mock_embed):
        """Test for embed_chunks function."""
        # Arrange
        mock_embed.return_value = {
            "status": "success",
            "embedded_chunks": [
                [0.1, 0.2, 0.3],
                [0.4, 0.5, 0.6]
            ]
        }
        
        # Act
        result = embed_chunks(["chunk1", "chunk2"])
        
        # Assert
        assert result["status"] == "success"
        assert len(result["embedded_chunks"]) == 2
        mock_embed.assert_called_once_with(["chunk1", "chunk2"])
    
    # ----- upload_embedded_chunks_to_index -----
    @patch("rag_app.rag.rag_service.upload_embedded_chunks_to_index")
    def test_upload_embedded_chunks_to_index(self, mock_upload):
        """Test for upload_embedded_chunks_to_index function."""
        # Arrange
        mock_upload.return_value = {
            "status": "success",
            "index_id": "index_123"
        }
        
        # Act
        result = upload_embedded_chunks_to_index(["embedded_chunk_1", "embedded_chunk_2"])
        
        # Assert
        assert result["status"] == "success"
        assert "index_id" in result
        mock_upload.assert_called_once_with(["embedded_chunk_1", "embedded_chunk_2"])
    
    # ----- send_status_update_to_service_bus -----
    @patch("rag_app.rag.rag_service.send_status_update_to_service_bus")
    def test_send_status_update_to_service_bus(self, mock_send):
        """Test for send_status_update_to_service_bus function."""
        # Arrange
        mock_send.return_value = {
            "status": "success",
            "message": "Status update sent successfully"
        }
        # sender = AsyncServiceBusSender(
        #     fully_qualified_namespace=payload.service_bus_config.fully_qualified_namespace,
        #     topic_name=payload.service_bus_config.topic_name,
        # )
        # Act
        # result = send_status_update_to_service_bus("update_message")
        
        # Assert
        # assert result["status"] == "success"
        # assert "message" in result
        # mock_send.assert_called_once_with("update_message")
        ...
    
    # ----- pull_and_initialize_file_from_blob -----
    @patch("rag_app.rag.rag_service.pull_and_initialize_file_from_blob")
    def test_pull_and_initialize_file_from_blob(self, mock_pull):
        """Test for pull_and_initialize_file_from_blob function."""
        # Arrange
        mock_pull.return_value = {
            "status": "success",
            "file_id": "123",
            "file_url": "https://example.blob/storage/file.pdf"
        }
        
        # Act
        result = pull_and_initialize_file_from_blob("file.pdf")
        
        # Assert
        assert result["status"] == "success"
        assert "file_id" in result
        mock_pull.assert_called_once_with("file.pdf")
    
    # ----- analyze_file_with_document_intelligence -----
    @patch("rag_app.rag.rag_service.analyze_file_with_document_intelligence")
    def test_analyze_file_with_document_intelligence(self, mock_analyze):
        """Test for analyze_file_with_document_intelligence function."""
        # Arrange
        mock_analyze.return_value = {
            "status": "success",
            "analysis_result": {"entities": ["entity1", "entity2"]}
        }
        
        # Act
        result = analyze_file_with_document_intelligence("file.pdf")
        
        # Assert
        assert result["status"] == "success"
        assert "analysis_result" in result
        mock_analyze.assert_called_once_with("file.pdf")
    
    # ----- convert_analyze_result_to_base_chunks -----
    @patch("rag_app.rag.rag_service.convert_analyze_result_to_base_chunks")
    def test_convert_analyze_result_to_base_chunks(self, mock_convert):
        """Test for convert_analyze_result_to_base_chunks function."""
        # Arrange
        mock_convert.return_value = {
            "status": "success",
            "base_chunks": ["chunk1", "chunk2"]
        }
        
        # Act
        result = convert_analyze_result_to_base_chunks({"entities": ["entity1", "entity2"]})
        
        # Assert
        assert result["status"] == "success"
        assert len(result["base_chunks"]) == 2
        mock_convert.assert_called_once_with({"entities": ["entity1", "entity2"]})
    
    # ----- extract_file_content_to_markdown -----
    @patch("rag_app.rag.rag_service.extract_file_content_to_markdown")
    def test_extract_file_content_to_markdown(self, mock_extract):
        """Test for extract_file_content_to_markdown function."""
        # Arrange
        mock_extract.return_value = {
            "status": "success",
            "markdown_content": "# Document Title\n\nContent here"
        }
        
        # Act
        result = extract_file_content_to_markdown("file.pdf")
        
        # Assert
        assert result["status"] == "success"
        assert "markdown_content" in result
        mock_extract.assert_called_once_with("file.pdf")
    
    # ----- search_index_for_relevant_chunks -----
    @patch("rag_app.rag.rag_service.search_index_for_relevant_chunks")
    def test_search_index_for_relevant_chunks(self, mock_search):
        """Test for search_index_for_relevant_chunks function."""
        # Arrange
        mock_search.return_value = {
            "status": "success",
            "relevant_chunks": ["chunk1", "chunk2"]
        }
        
        # Act
        result = search_index_for_relevant_chunks("sample query")
        
        # Assert
        assert result["status"] == "success"
        assert len(result["relevant_chunks"]) == 2
        mock_search.assert_called_once_with("sample query")
    
    # ----- convert_markdown_pages_to_base_chunks -----
    @patch("rag_app.rag.rag_service.convert_markdown_pages_to_base_chunks")
    def test_convert_markdown_pages_to_base_chunks(self, mock_convert):
        """Test for convert_markdown_pages_to_base_chunks function."""
        # Arrange
        mock_convert.return_value = {
            "status": "success",
            "base_chunks": ["chunk1", "chunk2"]
        }
        
        # Act
        result = convert_markdown_pages_to_base_chunks("# Markdown Page 1\nContent here")
        
        # Assert
        assert result["status"] == "success"
        assert len(result["base_chunks"]) == 2
        mock_convert.assert_called_once_with("# Markdown Page 1\nContent here")

