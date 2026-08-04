from fastapi import APIRouter, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from routes.schemes.nlp import PushRequest, SearchRequest
from models.ProjectModel import ProjectModel
from controllers.NLPController import NLPController
from models.enums.ResponseEnum import ResponseSignal
from models.ChunkModel import ChunkModel
from tqdm.auto import tqdm
import logging

logger = logging.getLogger('uvicorn.error')

nlp_router = APIRouter(
    prefix= "/api/v1/nlp",
    tags= ["api_v1","data"]
)

@nlp_router.post("/index/push/{project_id}")
async def index_project(request: Request, project_id: int, push_request: PushRequest):

    async with request.app.state.async_session() as db_session:
        project_model = await ProjectModel.create_instance(db_client=db_session)
        chunk_model = await ChunkModel.create_instance(db_client=db_session)
        
        project = await project_model.get_project_or_create_one(project_id=project_id)

        if not project:
            return JSONResponse(
                status_code=status.HTTP_404_NOT_FOUND,
                content={
                    "status": ResponseSignal.PROJECT_NOT_FOUND_ERROR.value
                }   
            )
        
        nlp_controller = NLPController(
            vectordb_client=request.app.state.vectordb_client,
            embedding_client=request.app.state.embedding_client,
            generation_client=request.app.state.generation_client,
            template_parser=request.app.state.template_parser
        )

        has_record = True
        page_no = 1
        inserted_items_count = 0
        idx = 0

        collection_name = nlp_controller.create_collection_name(project_id=project_id)

        _= await request.app.state.vectordb_client.create_collection(
            collection_name=collection_name,
            embedding_size=request.app.state.embedding_client.embedding_size,
            do_reset=push_request.do_reset
        )

        # setup batching
        total_chunks = await chunk_model.get_total_chunks_count(
            project_id=str(project.project_uuid)
        )

        # progress bar
        pbar = tqdm(total=total_chunks, desc="Vector Indexing", position=0)

        while has_record:
            page_chunks = await chunk_model.get_project_chunks(
                project_id=str(project.project_uuid),
                page_no=page_no
            )

            if len(page_chunks):
                page_no += 1

            if not page_chunks or len(page_chunks) == 0:
                has_record = False
                break

            chunk_ids = [chunk.chunk_id for chunk in page_chunks]
            idx += len(page_chunks)

            index_result = await nlp_controller.index_info_vector_db(
                project=project,
                chunks=page_chunks,
                chunk_ids=chunk_ids
            )

            if not index_result.get("success"):
                logger.error(
                    f"Failed to insert records into vector database for project {project.project_id}: "
                    f"{index_result.get('error')}"
                )
                return JSONResponse(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    content={
                        "status": ResponseSignal.INSERT_INTO_VECTORDB_ERROR.value,
                        "error": index_result.get("error"),
                        "stage": index_result.get("stage")
                    }   
                )
            
            pbar.update(len(page_chunks))
            inserted_items_count += len(page_chunks)
        pbar.close()
        
        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content={
                "status": ResponseSignal.INSERT_INTO_VECTORDB_SUCCESS.value,
                "inserted_items_count": inserted_items_count
            }
        )
        
@nlp_router.get("/index/info/{project_id}")
async def get_project_index_info(request: Request, project_id: int):

    async with request.app.state.async_session() as db_session:
        project_model = await ProjectModel.create_instance(db_client=db_session)
        project = await project_model.get_project_or_create_one(project_id=project_id)

        if not project:
            return JSONResponse(
                status_code=status.HTTP_404_NOT_FOUND,
                content={
                    "status": ResponseSignal.PROJECT_NOT_FOUND_ERROR.value
                }
            )

        nlp_controller = NLPController(
            vectordb_client=request.app.state.vectordb_client,
            embedding_client=request.app.state.embedding_client,
            generation_client=request.app.state.generation_client,
            template_parser=request.app.state.template_parser
        )
        
        collection_info = await nlp_controller.get_vector_db_collection_info(
            project=project
        )

        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content={
                "status": ResponseSignal.VECTORDB_COLLECTION_RETRIEVED.value,
                "collection_info": collection_info
            }
        )

@nlp_router.post("/index/search/{project_id}")
async def search_project_index(request: Request, project_id: int, search_request: SearchRequest):

    async with request.app.state.async_session() as db_session:
        project_model = await ProjectModel.create_instance(db_client=db_session)
        project = await project_model.get_project_or_create_one(project_id=project_id)

        if not project:
            return JSONResponse(
                status_code=status.HTTP_404_NOT_FOUND,
                content={
                    "status": ResponseSignal.PROJECT_NOT_FOUND_ERROR.value
                }
            )

        nlp_controller = NLPController(
            vectordb_client=request.app.state.vectordb_client,
            embedding_client=request.app.state.embedding_client,
            generation_client=request.app.state.generation_client,
            template_parser=request.app.state.template_parser
        )
        
        results = await nlp_controller.search_vector_db_collection(
            project=project,
            text=search_request.text,
            limit=search_request.limit
        )
        if not results.get("success"):
            logger.error(
                f"Failed to search vector database collection for project {project.project_id}: "
                f"{results.get('error')}"
            )
            return JSONResponse(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                content={
                    "status": ResponseSignal.VECTORDB_SEARCH_ERROR.value,
                    "error": results.get("error"),
                    "stage": results.get("stage")
                }   
            )   
        
        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content={
                "status": ResponseSignal.VECTORDB_SEARCH_SUCCESS.value,
                "results": results.get("results")
            }
        )

@nlp_router.post("/generate/answer/{project_id}")
async def answer_rag(request: Request, project_id: int, search_request: SearchRequest):
    
    async with request.app.state.async_session() as db_session:
        project_model = await ProjectModel.create_instance(db_client=db_session)
        project = await project_model.get_project_or_create_one(project_id=project_id)

        nlp_controller = NLPController(
            vectordb_client=request.app.state.vectordb_client,
            embedding_client=request.app.state.embedding_client,
            generation_client=request.app.state.generation_client,
            template_parser=request.app.state.template_parser
        )     

        rag_result = await nlp_controller.answer_rag_question(
            project=project,
            text=search_request.text,
            limit=search_request.limit
        )

        if isinstance(rag_result, dict) and not rag_result.get("success", True):
            logger.error(
                f"Failed to generate RAG answer for project {project.project_id}: "
                f"{rag_result.get('error')}"
            )
            return JSONResponse(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                content={
                    "status": ResponseSignal.RAG_ANSWER_ERROR.value,
                    "error": rag_result.get("error"),
                    "stage": rag_result.get("stage")
                }
            )

        answer, full_prompt, chat_history = rag_result

        if not answer:
            return JSONResponse(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                content={
                    "status": ResponseSignal.RAG_ANSWER_ERROR.value,
                    "error": "Failed to generate answer for the given question."
                }   
            )
        
        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content=jsonable_encoder({
                "status": ResponseSignal.RAG_ANSWER_SUCCESS.value,
                "answer": answer,
                "full_prompt": full_prompt,
                "chat_history": chat_history
            })
        )
