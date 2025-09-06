"""
SSB Coach 1A Backend - MongoDB ObjectId JSON Encoder
Fix for ObjectId serialization issues in FastAPI responses
"""

from fastapi.encoders import jsonable_encoder
from bson import ObjectId
from pydantic import BaseModel, Field
from typing import Optional, Any, Dict
import json
from datetime import datetime

class PyObjectId(ObjectId):
    """Custom ObjectId class for Pydantic validation."""
    @classmethod
    def __get_validators__(cls):
        yield cls.validate

    @classmethod
    def validate(cls, v):
        if not ObjectId.is_valid(v):
            raise ValueError("Invalid ObjectId")
        return ObjectId(v)

    @classmethod
    def __modify_schema__(cls, field_schema):
        field_schema.update(type="string")

class MongoBaseModel(BaseModel):
    """Base model for MongoDB documents with proper ObjectId handling."""
    id: Optional[PyObjectId] = Field(alias="_id", default=None)

    class Config:
        allow_population_by_field_name = True
        arbitrary_types_allowed = True
        json_encoders = {
            ObjectId: str,
            datetime: lambda v: v.isoformat()
        }
        
    def dict(self, by_alias: bool = True, exclude_none: bool = True, **kwargs):
        """Override dict method to properly handle ObjectId conversion."""
        data = super().dict(by_alias=by_alias, exclude_none=exclude_none, **kwargs)
        if "_id" in data and data["_id"] is not None:
            data["_id"] = str(data["_id"])
        if "id" in data and data["id"] is not None:
            data["id"] = str(data["id"])
        return data

def serialize_mongo_doc(doc: Dict[str, Any]) -> Dict[str, Any]:
    """
    Serialize MongoDB document for JSON response.
    Converts ObjectId to string and handles datetime objects.
    """
    if isinstance(doc, dict):
        for key, value in doc.items():
            if isinstance(value, ObjectId):
                doc[key] = str(value)
            elif isinstance(value, datetime):
                doc[key] = value.isoformat()
            elif isinstance(value, dict):
                doc[key] = serialize_mongo_doc(value)
            elif isinstance(value, list):
                doc[key] = [serialize_mongo_doc(item) if isinstance(item, dict) else item for item in value]
    return doc

class JSONEncoder(json.JSONEncoder):
    """Custom JSON encoder for MongoDB objects."""
    def default(self, o):
        if isinstance(o, ObjectId):
            return str(o)
        elif isinstance(o, datetime):
            return o.isoformat()
        return super().default(o)

# Export for use in main FastAPI app
json_encoder = JSONEncoder