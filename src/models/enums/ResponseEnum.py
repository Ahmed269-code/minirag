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

