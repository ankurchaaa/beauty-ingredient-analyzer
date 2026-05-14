from datetime import datetime
from pydantic import BaseModel, EmailStr, Field


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserCreate(BaseModel):
    email: EmailStr
    username: str = Field(min_length=3, max_length=100)
    password: str = Field(min_length=6)


class UserRead(BaseModel):
    id: int
    email: EmailStr
    username: str
    role: str

    model_config = {"from_attributes": True}


class ProductBase(BaseModel):
    name: str = Field(min_length=2, max_length=255)
    brand: str | None = None
    category: str = Field(min_length=2, max_length=100)
    ingredients_raw: str = Field(min_length=2)


class ProductCreate(ProductBase):
    pass


class ProductUpdate(BaseModel):
    name: str | None = None
    brand: str | None = None
    category: str | None = None
    ingredients_raw: str | None = None


class ProductRead(ProductBase):
    id: int
    owner_id: int
    created_at: datetime

    model_config = {"from_attributes": True}


class IngredientPropertyCreate(BaseModel):
    property_type: str
    risk_level: str = "low"
    description: str | None = None


class IngredientPropertyRead(IngredientPropertyCreate):
    id: int

    model_config = {"from_attributes": True}


class IngredientCreate(BaseModel):
    name: str
    description: str | None = None
    properties: list[IngredientPropertyCreate] = []


class IngredientRead(BaseModel):
    id: int
    name: str
    description: str | None = None
    properties: list[IngredientPropertyRead] = []

    model_config = {"from_attributes": True}


class AnalyzeRequest(BaseModel):
    product_name: str = "Unknown product"
    ingredients_raw: str


class AnalyzeResponse(BaseModel):
    score: int
    summary: str
    warnings: list[str]
    benefits: list[str]
    unknown_ingredients: list[str]


class AnalysisResultRead(BaseModel):
    id: int
    product_id: int
    score: int
    summary: str
    warnings: str
    benefits: str
    created_at: datetime

    model_config = {"from_attributes": True}
