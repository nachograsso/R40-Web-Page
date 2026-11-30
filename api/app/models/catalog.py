"""Catálogo: categorías, productos, variantes e imágenes."""

from decimal import Decimal

from sqlalchemy import BigInteger, CheckConstraint, ForeignKey, Index, Numeric, String, Text, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import AuditMixin, Base, IdMixin
from app.models.enums import CategoryStatus, ProductStatus, enum_type


class Category(IdMixin, AuditMixin, Base):
    __tablename__ = "categories"

    name: Mapped[str] = mapped_column(String(100))
    slug: Mapped[str] = mapped_column(String(120), unique=True)
    description: Mapped[str | None] = mapped_column(Text)
    status: Mapped[CategoryStatus] = mapped_column(
        enum_type(CategoryStatus, "status"),
        default=CategoryStatus.ACTIVA,
        server_default=CategoryStatus.ACTIVA.value,
    )
    sort_order: Mapped[int] = mapped_column(default=0, server_default=text("0"))

    products: Mapped[list["Product"]] = relationship(back_populates="category")


class Product(IdMixin, AuditMixin, Base):
    __tablename__ = "products"
    __table_args__ = (
        # Búsqueda por texto parcial (ILIKE '%...%') usando pg_trgm.
        Index(
            "ix_products_name_trgm",
            "name",
            postgresql_using="gin",
            postgresql_ops={"name": "gin_trgm_ops"},
        ),
    )

    name: Mapped[str] = mapped_column(String(150))
    slug: Mapped[str] = mapped_column(String(170), unique=True)
    description: Mapped[str | None] = mapped_column(Text)
    category_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("categories.id", ondelete="RESTRICT"), index=True
    )
    status: Mapped[ProductStatus] = mapped_column(
        enum_type(ProductStatus, "status"),
        default=ProductStatus.ACTIVO,
        server_default=ProductStatus.ACTIVO.value,
    )
    is_featured: Mapped[bool] = mapped_column(default=False, server_default=text("false"))

    category: Mapped[Category] = relationship(back_populates="products")
    variants: Mapped[list["ProductVariant"]] = relationship(
        back_populates="product", cascade="all, delete-orphan", order_by="ProductVariant.id"
    )
    images: Mapped[list["ProductImage"]] = relationship(
        back_populates="product", cascade="all, delete-orphan", order_by="ProductImage.sort_order"
    )


class ProductVariant(IdMixin, AuditMixin, Base):
    __tablename__ = "product_variants"
    __table_args__ = (
        CheckConstraint("price > 0", name="price_positive"),
        CheckConstraint("stock >= 0", name="stock_non_negative"),
    )

    product_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("products.id", ondelete="CASCADE"), index=True
    )
    sku: Mapped[str] = mapped_column(String(40), unique=True)
    size: Mapped[str | None] = mapped_column(String(20))
    color: Mapped[str | None] = mapped_column(String(30))
    price: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    stock: Mapped[int] = mapped_column(default=0, server_default=text("0"))
    is_active: Mapped[bool] = mapped_column(default=True, server_default=text("true"))

    product: Mapped[Product] = relationship(back_populates="variants")


class ProductImage(IdMixin, AuditMixin, Base):
    __tablename__ = "product_images"

    product_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("products.id", ondelete="CASCADE"), index=True
    )
    variant_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("product_variants.id", ondelete="SET NULL")
    )
    url: Mapped[str] = mapped_column(String(500))
    # Identificador en el storage (Cloudinary/R2) para poder borrarla.
    public_id: Mapped[str | None] = mapped_column(String(255))
    sort_order: Mapped[int] = mapped_column(default=0, server_default=text("0"))

    product: Mapped[Product] = relationship(back_populates="images")
    variant: Mapped[ProductVariant | None] = relationship()
