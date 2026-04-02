from .BaseController import BaseController
from src.controllers.ProjectController import ProjectController
from langchain_community.document_loaders import PyMuPDFLoader
from langchain_community.document_loaders import TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from src.models import ProcessingEnum
import os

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
            return PyMuPDFLoader(file_path)
        elif file_ext == ProcessingEnum.txt.value:
            return TextLoader(file_path, encoding='utf8') 
        else:
            raise ValueError(f"Unsupported file type: {file_ext}")    

    def get_file_content(self, file_id: str):

        loader = self.get_file_loader(file_id=file_id)
        if loader:
            documents = loader.load()
            return documents    
        
        return None


    def process_file_content(self, file_content: list, file_id: str, chunk_size: int = 100, 
                        overlap_size: int = 20):
        text_spiltter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=overlap_size,
            separators=["\n\n", "\n", " ", ""]
        )
        # extract texts and metadatas to create chunks and preserve metadata for each chunk
        file_content_texts = [rec.page_content for rec in file_content] 
        file_content_metadata = [rec.metadata for rec in file_content]
        
        chunks = text_spiltter.create_documents(
            texts=file_content_texts,
            metadatas=file_content_metadata
        )
        return chunks

