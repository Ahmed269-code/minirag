from .BaseController import BaseController
from fastapi import UploadFile
from src.models import ResponseSignal
from src.controllers.ProjectController import ProjectController # to access project paths
import re
import os

class DataController(BaseController):
    def __init__(self):
        super().__init__()
        self.size_scale = 1048576  # 1 MB in bytes

    def validate_uploaded_file(self, file: UploadFile):
        allowed_types = self.app_settings.FILE_ALLOWED_TYPE
        max_size_mb = self.app_settings.FILE_MAX_SIZE_MB

        if file.content_type not in allowed_types:
            return False, ResponseSignal.FILE_TYPE_NOT_SUPPORTED.value

        file.file.seek(0, 2)  # Move to end of file
        file_size = file.file.tell()
        file.file.seek(0)  # Reset to start of file

        if file_size > max_size_mb * self.size_scale:
            return False, ResponseSignal.FILE_SIZE_EXCEEDED.value

        return True, ResponseSignal.FILE_VALIDATION_SUCCESS.value

    def generate_unique_filepath(self, original_filename: str, project_id: str):
        random_key = self.generate_random_string()
        project_path = ProjectController().get_project_path(project_id=project_id)

        cleaned_file_name = self.get_clean_file_name(
            original_filename=original_filename
            )

        new_file_path = os.path.join(
            project_path,
            f"{random_key}_{cleaned_file_name}"
        )

        while os.path.exists(new_file_path):
            random_key = self.generate_random_string()
            new_file_path = os.path.join(
                project_path,
                f"{random_key}_{cleaned_file_name}"
            )

        return new_file_path,f'{random_key}_{cleaned_file_name}'

    def get_clean_file_name(self, original_filename: str):
        
        # remove special characters except for dots and replace spaces with underscores
        cleaned_file_name = re.sub(r'[^\w.]', '', original_filename)

        #remove spaces and replace with underscores
        cleaned_file_name = re.sub(r' ', '_', cleaned_file_name)
        return cleaned_file_name