from enum import Enum

class ResponseSignal(Enum):

    FILE_VALIDATION_SUCCESS = "File is valid."
    FILE_TYPE_NOT_SUPPORTED = "File type is not supported."
    FILE_SIZE_EXCEEDED = "File size exceeds the maximum limit."
    FILE_UPLOADED_SUCCESSFULLY = "File uploaded successfully."
    FILE_UPLOADED_FAILED = "File upload failed."

    PROCESSING_FAILED= "File processing failed."
    PROCESSING_SUCCESS= "File processed successfully."
    NO_FILES_ERROR = "No files found for the given project."
    FILE_ID_ERROR = "No file found with id"

    PROJECT_NOT_FOUND_ERROR = "Project not found."

    INSERT_INTO_VECTORDB_ERROR = "Error inserting record into vector database."
    INSERT_INTO_VECTORDB_SUCCESS = "Records inserted into vector database successfully."
    
    VECTORDB_COLLECTION_RETRIEVED = "Vector database collection information retrieved successfully."

    VECTORDB_SEARCH_SUCCESS = "Vector database search completed successfully."
    VECTORDB_SEARCH_ERROR = "Error occurred during vector database search."

    RAG_ANSWER_ERROR = "Error occurred during RAG answer generation."
    RAG_ANSWER_SUCCESS = "RAG answer generated successfully."


