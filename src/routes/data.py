from bson import ObjectId 
from fastapi import APIRouter, Depends, Request, UploadFile, status
from fastapi.responses import JSONResponse
import os

from src.models.db_schemes.data_chunks import DataChunk
from src.models.db_schemes import DataChunk , Asset, Project
from src.models.ChunkModel import ChunkModel # pyright: ignore[reportMissingImports]
from src.models.ProjectModel import ProjectModel
from src.models.AssetModel import AssetModel
from src.models.enums.AssetTypeEnum import AssetTypeEnum

from src.helpers.config import get_settings,Settings
from src.controllers import DataController, ProjectController, ProcessController
import aiofiles
from src.models import ResponseSignal
import logging
from src.routes.schemes.data import ProcessRequest
from src.models.ProjectModel import ProjectModel

logger = logging.getLogger('uvicorn.error')

data_router = APIRouter(
    prefix="/api/v1/data",
    tags=["api_v1", "data"]
)

@data_router.post("/upload/{project_id}")

async def upload_data(request: Request, project_id: str, file: UploadFile, app_settings = Depends(get_settings)):

    #Validate file type and size
    project_model = await ProjectModel.create_instance(db_client=request.app.state.db_client)

    project = await project_model.get_project_or_create_one(project_id=project_id)


    data_controller = DataController()
    is_valid,result_signal = data_controller.validate_uploaded_file(file=file)
    if not is_valid:
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={"message": result_signal}  
        )

    project_dir_path = ProjectController().get_project_path(project_id=project_id)
    file_path, file_id = data_controller.generate_unique_filepath(
        original_filename=file.filename,
         project_id=project_id
         )


    try:
        async with aiofiles.open(file_path, 'wb') as out_file:
            while chunk := await file.read(1024 * 1024):  # Read 1MB chunks
                await out_file.write(chunk)
    except Exception as e:

        logger.error(f"File upload failed: {e}")

        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "signal": ResponseSignal.FILE_UPLOAD_FAILED.value,
            }
        )
        

    # store asset into db
    asset_model = await AssetModel.create_instance(
        db_client=request.app.state.db_client
        )    
    
    asset_resource = Asset(
        asset_project_id = str(project.id),
        asset_type = AssetTypeEnum.file.value,
        asset_name = file_id,
        asset_size = os.path.getsize(file_path),
    )

    asset_record = await asset_model.create_asset(asset=asset_resource)
         

    return JSONResponse(
        content={
            "signal": ResponseSignal.FILE_UPLOADED_SUCCESSFULLY.value
            ,"file_id": asset_record.id
        }
    )

@data_router.post("/process/{project_id}")
async def process_endpoint(
    request: Request,
    project_id: str,
    process_request: ProcessRequest,
    app_settings = Depends(get_settings)
    ):
    
    file_id = process_request.file_id
    chunk_size = process_request.chunk_size
    overlap_size = process_request.overlap_size
    do_reset = process_request.do_reset

    project_model = await ProjectModel.create_instance(db_client=request.app.state.db_client)
    project = await project_model.get_project_or_create_one(project_id=project_id)

    chunk_model = ChunkModel(db_client=request.app.state.db_client)

    if do_reset == 1:
        deleted_count = await chunk_model.delete_chunks_by_project_id(project_id=str(project.id))
        logger.info(f"Deleted {deleted_count} chunks for project_id: {project_id}")


    assest_model = await AssetModel.create_instance(
            db_client=request.app.state.db_client
            )       

    project_files_ids = {}
    if process_request.file_id:
        asset_record = await assest_model.get_asset_record(
            asset_project_id=str(project.id),
            asset_name= process_request.file_id
            ) 
        
        if asset_record is None:
            return JSONResponse(
                status_code=status.HTTP_404_NOT_FOUND,
                content={
                    "signal": ResponseSignal.FILE_ID_ERROR.value
                }
            )
        project_files_ids = {str(asset_record.id): asset_record.asset_name}

            
    else:
        
        
        project_files = await assest_model.get_all_project_assets(
            asset_project_id=str(project.id),
            asset_type=AssetTypeEnum.file.value
        )

        project_files_ids = {str(record.id): record.asset_name for record in project_files}

        if len(project_files_ids) == 0:
            return JSONResponse(
                status_code=status.HTTP_404_NOT_FOUND,
                content={
                    "signal": ResponseSignal.NO_FILES_ERROR.value
                }
            )


    process_controller = ProcessController(project_id=project_id)

    no_records = 0
    no_files = 0

    chunk_model = await ChunkModel.create_instance(db_client=request.app.state.db_client)

    for assest_id, file_id in project_files_ids.items():

        file_content = process_controller.get_file_content(file_id=file_id)

        if file_content is None:
            logger.error("Error while processing file: {file_id}")
            continue

        file_chunks = process_controller.process_file_content(
            file_content=file_content,
            file_id=file_id,
            chunk_size=chunk_size,
            overlap_size=overlap_size
        )

        if file_chunks is None or len(file_chunks) == 0:
            return JSONResponse(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                content={
                    "signal": ResponseSignal.PROCESSING_FAILED.value,
                }
            )

        file_chunks_records = [
            DataChunk(
                chunk_text=chunk.page_content,
                chunk_metadata=chunk.metadata,
                chunk_order=i+1,
                chunk_project_id=str(project.id),
                chunk_asset_id = str(assest_id)
            )
            for i, chunk in enumerate(file_chunks)
        ]

        no_records += await chunk_model.insert_many_chunks(chunks=file_chunks_records)
        no_files += 1

    return JSONResponse(
        content={
            "signal": ResponseSignal.PROCESSING_SUCCESS.value,
            "inserted_chunks": no_records,
            "processed_files": no_files
        }
    ) 
