from .minirag_base import SQLAlchemyBase
from sqlalchemy import Column, String, Integer, DateTime, func, ForeignKey
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from sqlalchemy import Index
import uuid

class Asset(SQLAlchemyBase):
    __tablename__ = "assets"
    
    asset_id = Column(Integer, primary_key=True, autoincrement=True)
    asset_uuid = Column(UUID(as_uuid=True), default=uuid.uuid4, unique=True, nullable=False)

    asset_type = Column(String, nullable=False)
    asset_name = Column(String, nullable=False)
    asset_size = Column(Integer, nullable=False)
    asset_config = Column(JSONB, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    asset_project_id = Column(UUID(as_uuid=True), ForeignKey("projects.project_uuid", ondelete="CASCADE"), nullable=False)

    project = relationship("Project", back_populates="assets")
    chunks = relationship("DataChunk", back_populates="asset", cascade="all, delete-orphan")
    # back_populates= = assest not assets because it names in DataChunk as asset not assets to avoid error in relationship.

    __table_args__ = (
        Index("idx_asset_project_id", "asset_project_id"),
        Index("idx_asset_project_id_name", "asset_project_id", "asset_name", unique=True),
        Index("idx_asset_type", "asset_type"),
    )