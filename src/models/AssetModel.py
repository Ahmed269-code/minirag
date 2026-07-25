from models.BaseDataModel import BaseDataModel
from models.db_schemes import Asset
from sqlalchemy import select, and_
import uuid

class AssetModel(BaseDataModel):
    def __init__(self, db_client):
        super().__init__(db_client=db_client) # db_client is AsyncSession
        self.db_client = db_client

    @classmethod
    async def create_instance(cls, db_client):
        instance = cls(db_client=db_client)
        return instance

    async def create_asset(self, asset: Asset):
        try:
            self.db_client.add(asset)
            await self.db_client.commit()
            await self.db_client.refresh(asset)
            return asset
        except Exception:
            await self.db_client.rollback()
            raise

    async def get_all_project_assets(self, asset_project_id: str, asset_type: str):
        project_uuid = uuid.UUID(asset_project_id) if isinstance(asset_project_id, str) else asset_project_id
        stmt = select(Asset).where(
            Asset.asset_project_id == project_uuid,
            Asset.asset_type == asset_type
        )
        result = await self.db_client.execute(stmt)
        return list(result.scalars().all()) # return all assets for a project like get pdf, .txt, .md files.

    async def get_asset_record(self, asset_project_id: str, asset_name: str):
        project_uuid = uuid.UUID(asset_project_id) if isinstance(asset_project_id, str) else asset_project_id
        stmt = select(Asset).where(
            Asset.asset_project_id == project_uuid,
            Asset.asset_name == asset_name
        )
        result = await self.db_client.execute(stmt)
        return result.scalar_one_or_none() # return specific asset for a project like get pdf file.
