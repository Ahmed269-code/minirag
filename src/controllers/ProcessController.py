from .BaseController import BaseController
from src.controllers.ProjectController import ProjectController
from src.models import ProcessingEnum
from dataclasses import dataclass
import os


@dataclass
class DocumentChunk:
    page_content: str
    metadata: dict


class ProcessController(BaseController):
    def __init__(self, project_id: str):
        super().__init__()  
        self.project_id = project_id
        self.project_path = ProjectController().get_project_path(project_id=project_id)

    def get_file_extension(self, file_id: str):
        return os.path.splitext(file_id)[-1]

    def get_file_loader(self,file_id: str):
        
        file_ext = self.get_file_extension(file_id).lower()
        file_path = os.path.join(self.project_path, file_id)

        print(f"=======> Looking for file ID: '{file_id}'")
        print(f"=======> At full path: '{file_path}'")
        print(f"=======> Does it exist? {os.path.exists(file_path)}")

        if not os.path.exists(file_path):
            return None

        if file_ext == ProcessingEnum.pdf.value:
            return ("pdf", file_path)
        elif file_ext == ProcessingEnum.txt.value:
            return ("txt", file_path)
        else:
            raise ValueError(f"Unsupported file type: {file_ext}")    

    def get_file_content(self, file_id: str):

        loader = self.get_file_loader(file_id=file_id)
        if loader:
            loader_type, file_path = loader

            if loader_type == "txt":
                return self._load_text_file(file_path=file_path)

            if loader_type == "pdf":
                return self._load_pdf_file(file_path=file_path)
        
        return None

    def _load_text_file(self, file_path: str):
        with open(file_path, "r", encoding="utf8") as file:
            content = file.read()

        return [
            DocumentChunk(
                page_content=content,
                metadata={"source": file_path, "page": 1}
            )
        ]

    def _load_pdf_file(self, file_path: str):
        try:
            import fitz
        except ModuleNotFoundError:
            raise RuntimeError(
                "PDF processing requires PyMuPDF. Install `PyMuPDF` to enable PDF ingestion."
            )

        documents = []
        with fitz.open(file_path) as pdf_file:
            for page_index, page in enumerate(pdf_file, start=1):
                documents.append(
                    DocumentChunk(
                        page_content=page.get_text(),
                        metadata={"source": file_path, "page": page_index}
                    )
                )

        return documents

    def process_file_content(self, file_content: list, file_id: str, chunk_size: int = 100, 
                        overlap_size: int = 20):
        chunks = []
        step = max(chunk_size - overlap_size, 1)

        for record in file_content:
            text = record.page_content or ""
            metadata = record.metadata or {}

            if not text.strip():
                continue

            for start in range(0, len(text), step):
                chunk_text = text[start:start + chunk_size]
                if not chunk_text:
                    continue

                chunks.append(
                    DocumentChunk(
                        page_content=chunk_text,
                        metadata=metadata
                    )
                )

                if start + chunk_size >= len(text):
                    break

        return chunks
