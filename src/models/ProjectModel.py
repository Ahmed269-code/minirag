from src.models.BaseDataModel import BaseDataModel
from src.models.db_schemes.Project import Project
from src.models.enums.DataBaseEnum import DataBaseEnum

class ProjectModel(BaseDataModel):
    def __init__(self, db_client):
        super().__init__(db_client=db_client)
        self.collection = self.db_client[DataBaseEnum.COLLECTION_PROJECT_NAME.value]

    @classmethod
    async def create_instance(cls, db_client):
        instance = cls(db_client=db_client)
        await instance.init_collection() # to ensure the collection and indexes are created before any operations
        return instance    


    async def init_collection(self):
        all_collections = await self.db_client.list_collection_names()
        if DataBaseEnum.COLLECTION_PROJECT_NAME.value not in all_collections: 
            self.collection = self.db_client[DataBaseEnum.COLLECTION_PROJECT_NAME.value]
            indexes = Project.get_indexes() # to create object from project class directly and call get_indexes method to get the indexes list
            for index in indexes:
                await self.collection.create_index( # create index for project_id to ensure uniqueness and improve query performance
                    index["key"],
                    name=index["name"],
                    unique=index["unique"]
                )


    async def create_project(self, project_name: str):
        project = Project(project_id=project_name)  # هنا كل شيء تمام
        result = await self.collection.insert_one(project.model_dump(exclude={"id"}))  # استثناء الحقل id لأنه سيتم إنشاؤه تلقائيًا بواسطة MongoDB
        project.id = result.inserted_id
        return project

    async def get_project_or_create_one(self, project_id: str):
        p_id = str(project_id)
        
        # خطوة واحدة سحرية: "لو لقيت الـ project_id ده حدثه، ولو ملقيتوش انشئه"
        # ده بيقفل الباب تماماً قدام الـ DuplicateKeyError
        await self.collection.update_one(
            {"project_id": p_id}, 
            {"$set": {"project_id": p_id, "project_name": p_id}}, 
            upsert=True
        )

        # هات الداتا اللي أكيد بقت موجودة دلوقتي
        record = await self.collection.find_one({"project_id": p_id})
        record["_id"] = str(record["_id"])
        return Project(**record)
    
    async def get_all_projects(self,page: int = 1, page_size: int = 10):
        # count total docs
        total_docs = await self.collection.count_documents({})

        # cal total pages 
        total_pages = total_docs // page_size
        if total_docs % page_size > 0:
            total_pages += 1 # because dividing in python is floor division, so we need to add 1 if there is a remainder
        
        # limit and skip
        cursor = await self.collection.find.skip((page -1) * page_size).limit(page_size)
        projects = []
        async for record in cursor:
            projects.append(Project(**record))

        return projects, total_pages