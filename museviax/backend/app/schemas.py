import re
from typing import Literal

from pydantic import BaseModel, EmailStr, Field, field_validator

CATEGORIES = ["Tops", "Bottoms", "Dresses", "Outerwear", "Footwear", "Accessories"]
Category = Literal["Tops", "Bottoms", "Dresses", "Outerwear", "Footwear", "Accessories"]


class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=64)
    full_name: str = Field(min_length=1, max_length=100)
    store_name: str = Field(min_length=2, max_length=100)

    @field_validator("password")
    @classmethod
    def strong(cls, v):
        if not re.search(r"[A-Za-z]", v) or not re.search(r"\d", v):
            raise ValueError("password must contain at least one letter and one number")
        if len(v.encode()) > 72:
            raise ValueError("password is too long")
        return v

    @field_validator("full_name", "store_name")
    @classmethod
    def strip(cls, v):
        v = v.strip()
        if not v:
            raise ValueError("must not be blank")
        return v


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=72)


class SizeIn(BaseModel):
    label: str = Field(min_length=1, max_length=10)
    quantity: int = Field(ge=0, le=100000)

    @field_validator("label")
    @classmethod
    def norm(cls, v):
        v = v.strip().upper()
        if not v or not re.fullmatch(r"[A-Z0-9./\- ]{1,10}", v):
            raise ValueError("size label may contain letters, numbers, '.', '/' and '-' only")
        return v


class ProductIn(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    description: str = Field(default="", max_length=1000)
    price_inr: float = Field(gt=0, le=1_000_000)
    category: Category
    color_hex: str | None = Field(default=None, pattern=r"^#[0-9a-fA-F]{6}$")
    is_available: bool = True
    sizes: list[SizeIn] = Field(default_factory=list, max_length=15)

    @field_validator("name")
    @classmethod
    def strip_name(cls, v):
        v = v.strip()
        if not v:
            raise ValueError("must not be blank")
        return v

    @field_validator("sizes")
    @classmethod
    def unique_sizes(cls, v):
        labels = [s.label for s in v]
        if len(labels) != len(set(labels)):
            raise ValueError("duplicate size labels")
        return v


class InteractionIn(BaseModel):
    session_id: str = Field(min_length=36, max_length=36)
    recommendation_id: int
    interaction_type: Literal["click"] = "click"
