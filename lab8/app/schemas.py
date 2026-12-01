from pydantic import BaseModel, Field, ConfigDict

class CategoryCreate(BaseModel):
    name: str = Field(min_length=1, max_length=80)

class CategoryOut(BaseModel):
    id: int
    name: str
    model_config = ConfigDict(from_attributes=True)

class ProductBase(BaseModel):
    category_id: int = Field(gt=0)
    name: str = Field(min_length=1, max_length=120)
    price: float = Field(ge=0, le=1_000_000_000)
    stock: int = Field(ge=0, le=2_000_000_000)
    description: str = Field(default="", max_length=2000)

class ProductCreate(ProductBase):
    pass

class ProductUpdate(ProductBase):
    pass

class ProductOut(ProductBase):
    id: int

class ProductPage(BaseModel):
    items: list[ProductOut]
    total: int
    page: int
    per_page: int
    pages: int
