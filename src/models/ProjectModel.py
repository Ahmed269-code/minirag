from models.BaseDataModel import BaseDataModel
from models.db_schemes import Project
from sqlalchemy import select, func
from typing import Optional
from sqlalchemy.future import select
from sqlalchemy.exc import IntegrityError
from typing import Union
from typing import Tuple,List
from math import ceil

class ProjectModel(BaseDataModel):
    def __init__(self, db_client):
        super().__init__(db_client=db_client) # db_client is AsyncSession
        self.db_client = db_client

    @classmethod
    async def create_instance(cls, db_client):
        instance = cls(db_client=db_client)
        return instance

    async def create_project(self, project: Optional[Project] = None):
        """
        Creates a new Project instance.
        PostgreSQL autoincrements project_id and automatically generates project_uuid.
        """
        if project is None:
            project = Project()
        try:
            self.db_client.add(project)
            await self.db_client.commit()
            await self.db_client.refresh(project)
            return project
        except Exception:
            await self.db_client.rollback()
            raise

    async def get_project_or_create_one(self, project_id: Union[int, str]):
        """
        Retrieves a project by integer project_id, or creates a new one if not found.
        """
        p_id = int(project_id)
        stmt = select(Project).where(Project.project_id == p_id)
        result = await self.db_client.execute(stmt)
        project = result.scalar_one_or_none()

        if project:
            return project

        try:
            project_rec = Project(project_id=p_id) # Project is whole SQLAlchemy object has many fields - all are auto-generated except project_id (which is passed as argument)
            project = await self.create_project(project=project_rec)
            return project
            
        except IntegrityError:

            await self.db_client.rollback()
            result = await self.db_client.execute(stmt)
            project = result.scalar_one_or_none()

    
    async def get_all_projects(self, page: int = 1, page_size: int = 10) -> Tuple[List[Project], int]:

        page = max(1, page)
        page_size = max(1, page_size)

        #1. count total_projects
        count_stmt = select(func.count(Project.project_id))
        count_result = await self.db_client.execute(count_stmt)
        total_docs = count_result.scalar() or 0

        # 2. calculate total_pages
        total_pages = ceil(total_docs / page_size) if total_docs > 0 else 0

        # 3. Query records with ORDER BY for deterministic pagination
        stmt = (
            select(Project)
            .order_by(Project.project_created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size))
        result = await self.db_client.execute(stmt)
        projects = list(result.scalars().all())
        
        return projects, total_pages