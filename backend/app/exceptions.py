"""Custom errors. Services raise them; main.py turns them into HTTP responses."""


class DocumentError(Exception):
    status_code = 400

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


class UnsupportedFileTypeError(DocumentError):
    status_code = 415  # Unsupported Media Type


class FileTooLargeError(DocumentError):
    status_code = 413  # Payload Too Large


class PDFExtractionError(DocumentError):
    status_code = 422  # Unprocessable Content: request understood, file unusable


class DocumentNotFoundError(DocumentError):
    status_code = 404


class EmbeddingError(DocumentError):
    status_code = 503  # Service Unavailable: the embedding model could not run
