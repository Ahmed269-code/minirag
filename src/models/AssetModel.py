from src.models.BaseDataModel import BaseDataModel
from src.models.enums.DataBaseEnum import DataBaseEnum
from src.models.db_schemes.asset import Asset
from bson.objectid import ObjectId

class AssetModel(BaseDataModel):

    def __init__(self, db_client: object):
        super().__init__(db_client=db_client)# super() = خد اللي في الأب بدل ما تعيد كتابته
        # تأكد إنك بتستخدم الكولكشن الصح، هنا كان مكتوب COLLECTION_PROJECT_NAME
        self.collection = self.db_client[DataBaseEnum.COLLECTION_ASSET_NAME.value] 

    @classmethod
    async def create_instance(cls, db_client: object):
        instance = cls(db_client)
        await instance.init_collection()
        return instance
    
    async def init_collection(self):
        all_collection = await self.db_client.list_collection_names()
        if DataBaseEnum.COLLECTION_ASSET_NAME.value not in all_collection:
            self.collection = self.db_client[DataBaseEnum.COLLECTION_ASSET_NAME.value]
            indexs = Asset.get_indexes()
            for index in indexs:
                await self.collection.create_index(
                    index["key"],
                    name=index["name"],
                    unique=index["unique"]
                )

    async def create_asset(self, asset: Asset):
        # 1. تحويل الموديل لـ Dictionary
        asset_dict = asset.model_dump(exclude={"id"}, by_alias=True)
        
        # 2. تحويل الـ string id لـ ObjectId عشان المونجو
        asset_dict["asset_project_id"] = str(asset_dict["asset_project_id"])
        # ليه حولناه لـ ObjectId؟ إحنا استلمناه من الـ Pydantic كنص (str).
        #  بس عشان نحفظه في MongoDB كمرجع (Reference) سليم ونقدر نعمل عليه بحث سريع (Indexing) أو نربطه بجدول المشاريع،
        #  كان لازم نحوله لـ ObjectId وإحنا داخلين الداتابيز.

        # 3. الحفظ في الداتابيز
        result = await self.collection.insert_one(asset_dict)
        
        # 4. تحديث الموديل بالـ ID الجديد كنص
        asset.id = str(result.inserted_id)
        #وإنت راجع من الـ Database تقرأ أو ترجع بيانات للـ API: لازم تترجم الـ ObjectId ترجعه لـ str.
        return asset 
    
    async def get_all_project_assets(self, asset_project_id: str, asset_type: str):
        cursor = self.collection.find({"asset_project_id": str(asset_project_id), "asset_type": asset_type})
        assets = []
        async for record in cursor:
            record["_id"] = str(record["_id"])
            record["asset_project_id"] = str(record["asset_project_id"])
            assets.append(Asset(**record))
        return assets
    
    async def get_asset_record(self, asset_project_id: str, asset_name: str):
        # 1. بنستخدم find_one وبنعمل لها await مباشرة
        record = await self.collection.find_one({
            "asset_project_id": str(asset_project_id), 
            "asset_name": asset_name
        })
        
        # 2. لو لقينا السجل، بنحوله لموديل Asset ونرجعه
        if record:
            record["_id"] = str(record["_id"])
            record["asset_project_id"] = str(record["asset_project_id"])
            return Asset(**record)
        
        # 3. لو ملقيناش حاجة بنرجع None
        return None

