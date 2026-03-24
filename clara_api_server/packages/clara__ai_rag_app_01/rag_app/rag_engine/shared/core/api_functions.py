from pypdf import P






@beartype
async def pull_initialize_file_from_blob(
    azure_blob_config: AzureBlobStorageConfig 
) -> BlobFile:

    # Pull Blo from Azure Blob Storages 
    container_manager = AzureAzureContinerManager(
      account_url = azure_blob_config.endpoint
   ) 
    try:
       file_bytes = await container_manager.read_blob(
            container_name = azure_blob_config.source_blob_contanier,
            blob_name= azure_blob_config.source_blob_path,
      )
    except ResoureNotFoundError as e:
      raise DataNotFoundExpection("Input blib not found", e)
    blob = BlobFile(
       data = file_bytes, blob_path=azure_blob_config.source_blob_path 
    )

    # Unwrap PDF if necessary 
    if process_secured_pdf and blob.extension == ".pdf":
       blob.unwarp_pdf()
    return blob


