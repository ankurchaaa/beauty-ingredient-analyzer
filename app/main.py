from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session, joinedload
from .analysis import analyze_ingredients
from .database import Base, engine, get_db
from .dependencies import get_current_user
from .models import AnalysisResult, Ingredient, IngredientProperty, Product, User
from .schemas import (
    AnalysisResultRead,
    AnalyzeRequest,
    AnalyzeResponse,
    IngredientCreate,
    IngredientRead,
    ProductCreate,
    ProductRead,
    ProductUpdate,
    Token,
    UserCreate,
    UserRead,
)
from .security import create_access_token, hash_password, verify_password

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Beauty Ingredient Analyzer",
    description="REST API для анализа состава косметики",
    version="1.0.0",
)


def seed_ingredients(db: Session) -> None:
    if db.query(Ingredient).count() > 0:
        return

    data = [
        ("Glycerin", "Увлажнитель", [("moisturizing", "low", "Glycerin помогает удерживать влагу в коже")]),
        ("Niacinamide", "Активный компонент", [("anti_acne", "low", "Niacinamide помогает при воспалениях и поддерживает барьер кожи")]),
        ("Panthenol", "Успокаивающий компонент", [("soothing", "low", "Panthenol успокаивает кожу")]),
        ("Parfum", "Отдушка", [("allergen", "medium", "Parfum может быть потенциальным аллергеном")]),
        ("Alcohol Denat.", "Спирт", [("irritant", "medium", "Alcohol Denat. может раздражать чувствительную кожу")]),
        ("Coconut Oil", "Масло", [("comedogenic", "medium", "Coconut Oil может быть комедогенным для склонной к акне кожи")]),
        ("Tocopherol", "Витамин E", [("antioxidant", "low", "Tocopherol работает как антиоксидант")]),
    ]

    for name, description, properties in data:
        ingredient = Ingredient(name=name, description=description)
        db.add(ingredient)
        db.flush()
        for property_type, risk_level, prop_description in properties:
            db.add(
                IngredientProperty(
                    ingredient_id=ingredient.id,
                    property_type=property_type,
                    risk_level=risk_level,
                    description=prop_description,
                )
            )
    db.commit()


@app.on_event("startup")
def startup_event() -> None:
    db = next(get_db())
    seed_ingredients(db)
    db.close()


# Seed data is also added at import time so tests and local runs have demo ingredients immediately.
_demo_db = next(get_db())
seed_ingredients(_demo_db)
_demo_db.close()


@app.get("/")
def root() -> dict:
    return {"message": "Beauty Ingredient Analyzer API"}


@app.post("/auth/register", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def register(user_data: UserCreate, db: Session = Depends(get_db)) -> User:
    existing = db.query(User).filter(
        (User.email == user_data.email) | (User.username == user_data.username)
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="User with this email or username already exists")

    user = User(
        email=user_data.email,
        username=user_data.username,
        hashed_password=hash_password(user_data.password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@app.post("/auth/login", response_model=Token)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)) -> Token:
    user = db.query(User).filter(User.username == form_data.username).first()
    if user is None or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Incorrect username or password")
    token = create_access_token({"sub": user.username})
    return Token(access_token=token)


@app.get("/users/me", response_model=UserRead)
def read_me(current_user: User = Depends(get_current_user)) -> User:
    return current_user


@app.post("/products", response_model=ProductRead, status_code=status.HTTP_201_CREATED)
def create_product(
    product_data: ProductCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Product:
    product = Product(**product_data.model_dump(), owner_id=current_user.id)
    db.add(product)
    db.commit()
    db.refresh(product)
    return product


@app.get("/products", response_model=list[ProductRead])
def list_products(db: Session = Depends(get_db)) -> list[Product]:
    return db.query(Product).all()


@app.get("/products/{product_id}", response_model=ProductRead)
def get_product(product_id: int, db: Session = Depends(get_db)) -> Product:
    product = db.query(Product).filter(Product.id == product_id).first()
    if product is None:
        raise HTTPException(status_code=404, detail="Product not found")
    return product


@app.put("/products/{product_id}", response_model=ProductRead)
def update_product(
    product_id: int,
    product_data: ProductUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Product:
    product = db.query(Product).filter(Product.id == product_id).first()
    if product is None:
        raise HTTPException(status_code=404, detail="Product not found")
    if product.owner_id != current_user.id and current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Not enough permissions")

    for field, value in product_data.model_dump(exclude_unset=True).items():
        setattr(product, field, value)
    db.commit()
    db.refresh(product)
    return product


@app.delete("/products/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_product(
    product_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    product = db.query(Product).filter(Product.id == product_id).first()
    if product is None:
        raise HTTPException(status_code=404, detail="Product not found")
    if product.owner_id != current_user.id and current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Not enough permissions")
    db.delete(product)
    db.commit()


@app.post("/ingredients", response_model=IngredientRead, status_code=status.HTTP_201_CREATED)
def create_ingredient(
    ingredient_data: IngredientCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Ingredient:
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Only admin can create ingredients")

    existing = db.query(Ingredient).filter(Ingredient.name == ingredient_data.name).first()
    if existing:
        raise HTTPException(status_code=400, detail="Ingredient already exists")

    ingredient = Ingredient(
        name=ingredient_data.name,
        description=ingredient_data.description,
    )
    db.add(ingredient)
    db.flush()
    for prop in ingredient_data.properties:
        db.add(IngredientProperty(ingredient_id=ingredient.id, **prop.model_dump()))
    db.commit()
    db.refresh(ingredient)
    return ingredient


@app.get("/ingredients", response_model=list[IngredientRead])
def list_ingredients(db: Session = Depends(get_db)) -> list[Ingredient]:
    return db.query(Ingredient).options(joinedload(Ingredient.properties)).all()


@app.get("/ingredients/search", response_model=list[IngredientRead])
def search_ingredients(name: str, db: Session = Depends(get_db)) -> list[Ingredient]:
    return (
        db.query(Ingredient)
        .options(joinedload(Ingredient.properties))
        .filter(Ingredient.name.ilike(f"%{name}%"))
        .all()
    )


@app.post("/analyze", response_model=AnalyzeResponse)
def analyze(request: AnalyzeRequest, db: Session = Depends(get_db)) -> dict:
    return analyze_ingredients(db, request.ingredients_raw)


@app.post("/products/{product_id}/analyze", response_model=AnalysisResultRead)
def analyze_product(
    product_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AnalysisResult:
    product = db.query(Product).filter(Product.id == product_id).first()
    if product is None:
        raise HTTPException(status_code=404, detail="Product not found")
    if product.owner_id != current_user.id and current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Not enough permissions")

    result = analyze_ingredients(db, product.ingredients_raw)
    saved_result = AnalysisResult(
        product_id=product.id,
        score=result["score"],
        summary=result["summary"],
        warnings="; ".join(result["warnings"]),
        benefits="; ".join(result["benefits"]),
    )
    db.add(saved_result)
    db.commit()
    db.refresh(saved_result)
    return saved_result


@app.get("/analysis/{analysis_id}", response_model=AnalysisResultRead)
def get_analysis(analysis_id: int, db: Session = Depends(get_db)) -> AnalysisResult:
    result = db.query(AnalysisResult).filter(AnalysisResult.id == analysis_id).first()
    if result is None:
        raise HTTPException(status_code=404, detail="Analysis result not found")
    return result
