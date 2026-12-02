"""PostgreSQL schema (SQLAlchemy models)."""
from datetime import datetime, timezone

from sqlalchemy import (JSON, Boolean, DateTime, ForeignKey, Index, Integer, Numeric, String, Text,
                        UniqueConstraint)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


def utcnow():
    return datetime.now(timezone.utc)


class User(Base):
    """Store-owner accounts. Customers never need an account."""

    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    full_name: Mapped[str] = mapped_column(String(100))
    role: Mapped[str] = mapped_column(String(20), default="store_owner")
    is_sample: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    store: Mapped["Store"] = relationship(back_populates="owner", uselist=False)


class Store(Base):
    __tablename__ = "stores"
    id: Mapped[int] = mapped_column(primary_key=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True)
    name: Mapped[str] = mapped_column(String(100))
    slug: Mapped[str] = mapped_column(String(120), unique=True, index=True)
    is_sample: Mapped[bool] = mapped_column(Boolean, default=False)  # True = development sample data
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    owner: Mapped[User] = relationship(back_populates="store")
    products: Mapped[list["Product"]] = relationship(back_populates="store", cascade="all, delete-orphan")


class Product(Base):
    __tablename__ = "products"
    id: Mapped[int] = mapped_column(primary_key=True)
    store_id: Mapped[int] = mapped_column(ForeignKey("stores.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(150))
    description: Mapped[str] = mapped_column(Text, default="")
    price_inr: Mapped[float] = mapped_column(Numeric(10, 2))
    category: Mapped[str] = mapped_column(String(30), index=True)
    color_hex: Mapped[str | None] = mapped_column(String(7), nullable=True)
    color_name: Mapped[str | None] = mapped_column(String(40), nullable=True)
    is_available: Mapped[bool] = mapped_column(Boolean, default=True)
    is_sample: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)
    store: Mapped[Store] = relationship(back_populates="products")
    images: Mapped[list["ProductImage"]] = relationship(
        back_populates="product", cascade="all, delete-orphan", order_by="ProductImage.position, ProductImage.id")
    sizes: Mapped[list["ProductSize"]] = relationship(
        back_populates="product", cascade="all, delete-orphan", order_by="ProductSize.id")


class ProductImage(Base):
    __tablename__ = "product_images"
    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id", ondelete="CASCADE"), index=True)
    file_name: Mapped[str] = mapped_column(String(100))
    position: Mapped[int] = mapped_column(Integer, default=0)
    product: Mapped[Product] = relationship(back_populates="images")


class ProductSize(Base):
    __tablename__ = "product_sizes"
    __table_args__ = (UniqueConstraint("product_id", "label", name="uq_product_size"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id", ondelete="CASCADE"), index=True)
    label: Mapped[str] = mapped_column(String(10))
    product: Mapped[Product] = relationship(back_populates="sizes")
    inventory: Mapped["Inventory"] = relationship(back_populates="size", uselist=False, cascade="all, delete-orphan")


class Inventory(Base):
    """Stock quantity per product size."""

    __tablename__ = "inventory"
    id: Mapped[int] = mapped_column(primary_key=True)
    product_size_id: Mapped[int] = mapped_column(ForeignKey("product_sizes.id", ondelete="CASCADE"), unique=True)
    quantity: Mapped[int] = mapped_column(Integer, default=0)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)
    size: Mapped[ProductSize] = relationship(back_populates="inventory")


class StylingSession(Base):
    """One customer analysis. The photo itself is NOT stored unless image_saved is True (explicit consent)."""

    __tablename__ = "styling_sessions"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    store_id: Mapped[int] = mapped_column(ForeignKey("stores.id", ondelete="CASCADE"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    image_saved: Mapped[bool] = mapped_column(Boolean, default=False)
    image_file: Mapped[str | None] = mapped_column(String(100), nullable=True)
    result: Mapped["OutfitAnalysisResult"] = relationship(back_populates="session", uselist=False, cascade="all, delete-orphan")
    recommendations: Mapped[list["ProductRecommendation"]] = relationship(
        back_populates="session", cascade="all, delete-orphan", order_by="ProductRecommendation.rank")


class OutfitAnalysisResult(Base):
    __tablename__ = "outfit_analysis_results"
    id: Mapped[int] = mapped_column(primary_key=True)
    session_id: Mapped[str] = mapped_column(ForeignKey("styling_sessions.id", ondelete="CASCADE"), unique=True)
    score: Mapped[int] = mapped_column(Integer)
    style_label: Mapped[str] = mapped_column(String(60))
    detector: Mapped[str] = mapped_column(String(60))
    payload: Mapped[dict] = mapped_column(JSON)  # the full analysis (colours, categories, breakdown, advice...)
    session: Mapped[StylingSession] = relationship(back_populates="result")


class ProductRecommendation(Base):
    __tablename__ = "product_recommendations"
    id: Mapped[int] = mapped_column(primary_key=True)
    session_id: Mapped[str] = mapped_column(ForeignKey("styling_sessions.id", ondelete="CASCADE"), index=True)
    product_id: Mapped[int | None] = mapped_column(ForeignKey("products.id", ondelete="SET NULL"), nullable=True, index=True)
    match_score: Mapped[int] = mapped_column(Integer)
    reason: Mapped[str] = mapped_column(Text)
    rank: Mapped[int] = mapped_column(Integer, default=0)
    session: Mapped[StylingSession] = relationship(back_populates="recommendations")
    product: Mapped[Product | None] = relationship()
    interactions: Mapped[list["RecommendationInteraction"]] = relationship(cascade="all, delete-orphan")


class RecommendationInteraction(Base):
    __tablename__ = "recommendation_interactions"
    id: Mapped[int] = mapped_column(primary_key=True)
    recommendation_id: Mapped[int] = mapped_column(ForeignKey("product_recommendations.id", ondelete="CASCADE"), index=True)
    interaction_type: Mapped[str] = mapped_column(String(20), default="click")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
