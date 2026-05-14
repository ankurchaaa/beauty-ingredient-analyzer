from datetime import datetime, timezone
from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import relationship
from .database import Base


class User(Base):
    """Application user."""

    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    username = Column(String(100), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role = Column(String(50), default="user", nullable=False)

    products = relationship("Product", back_populates="owner")


class Product(Base):
    """Cosmetic product uploaded by user."""

    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), index=True, nullable=False)
    brand = Column(String(255), nullable=True)
    category = Column(String(100), nullable=False)
    ingredients_raw = Column(Text, nullable=False)
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    owner = relationship("User", back_populates="products")
    analyses = relationship("AnalysisResult", back_populates="product", cascade="all, delete")


class Ingredient(Base):
    """Cosmetic ingredient."""

    __tablename__ = "ingredients"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), unique=True, index=True, nullable=False)
    description = Column(Text, nullable=True)

    properties = relationship("IngredientProperty", back_populates="ingredient", cascade="all, delete")


class IngredientProperty(Base):
    """Property of an ingredient, for example allergen or moisturizing."""

    __tablename__ = "ingredient_properties"
    __table_args__ = (UniqueConstraint("ingredient_id", "property_type", name="unique_ingredient_property"),)

    id = Column(Integer, primary_key=True, index=True)
    ingredient_id = Column(Integer, ForeignKey("ingredients.id"), nullable=False)
    property_type = Column(String(100), nullable=False)
    risk_level = Column(String(50), default="low", nullable=False)
    description = Column(Text, nullable=True)

    ingredient = relationship("Ingredient", back_populates="properties")


class AnalysisResult(Base):
    """Saved analysis result for a product."""

    __tablename__ = "analysis_results"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    score = Column(Integer, nullable=False)
    summary = Column(Text, nullable=False)
    warnings = Column(Text, default="", nullable=False)
    benefits = Column(Text, default="", nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    product = relationship("Product", back_populates="analyses")
