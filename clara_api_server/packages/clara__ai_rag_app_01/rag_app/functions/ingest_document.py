


async def ingest_docuemnt() -> :
    try:
        file = await pull_and_initialize_file_from_blob(
            azure_blob_config=payload.blob_config
        )
    except Exception as e:
        raise e
