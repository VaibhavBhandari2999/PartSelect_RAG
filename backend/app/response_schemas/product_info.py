from pydantic import BaseModel, AnyUrl, Field
from typing import Optional, List, Literal, Union

Availability = Literal["in_stock", "limited", "out_of_stock", "unknown"]

class Price(BaseModel):
    value: Optional[float] = None
    display: Optional[str] = None

class InstallInfo(BaseModel):
    difficulty: Optional[Literal["Really Easy", "Very Easy", "Easy", "Moderate", "Hard"]] = None
    time_min: Optional[int] = None
    time_max: Optional[int] = None

class ProductCard(BaseModel):
    ps_num: str
    name: Optional[str] = None
    brand: Optional[str] = None
    appliance: Optional[str] = None
    price: Price = Price()
    availability: Availability = "unknown"
    availability_display: Optional[str] = None
    manufacturer: Optional[str] = None
    manufactured_for: Optional[str] = None
    description: Optional[str] = None
    install: InstallInfo = InstallInfo()
    product_url: Optional[AnyUrl] = None
    image_url: Optional[AnyUrl] = None
    video_url: Optional[AnyUrl] = None
    rating_value: Optional[float] = None
    rating_count: Optional[int] = None
    replaces: Optional[List[str]] = None
    cross_reference_models: Optional[List[str]] = None

class ProductInfoGeneric(BaseModel):
    product: ProductCard
    followups: Optional[List[str]] = None
    citations: Optional[List[dict]] = None

class ProductInfoAttribute(BaseModel):
    ps_num: str
    requested_attribute: str
    value: Optional[Union[str, float]] = None
    display: Optional[str] = None
    units: Optional[str] = None
    product_url: Optional[AnyUrl] = None
    context_note: Optional[str] = Field(default=None, max_length=150)
    followups: Optional[List[str]] = None
    citations: Optional[List[dict]] = None
