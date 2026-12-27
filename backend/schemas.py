from pydantic import BaseModel, Field, field_validator
from typing import Literal

DietType = Literal['veg', 'jain', 'eggetarian', 'nonveg']

ALLERGEN_NORMALIZE = {
    'peanuts': 'peanut',
    'dairy/milk': 'dairy',
    'milk': 'dairy',
    'lactose': 'dairy',
    'eggs': 'egg',
    'prawns': 'shellfish',
    'prawn': 'shellfish',
    'shrimp': 'shellfish',
    'soya': 'soy',
    'wheat': 'gluten',
    'tree nut': 'tree_nut',
    'tree nuts': 'tree_nut',
    'nuts': 'tree_nut',
    'nut': 'tree_nut',
}


class ProfileInput(BaseModel):
    diet: DietType
    allergens: list[str] = Field(default_factory=list)
    city: str = Field(min_length=2)
    budget: int = Field(default=500, ge=1, le=100000)
    address: str | None = None
    latitude: float | None = None
    longitude: float | None = None

    @field_validator('allergens')
    @classmethod
    def clean_allergens(cls, values):
        cleaned = set()
        for v in values:
            item = v.strip().lower()
            if item:
                cleaned.add(ALLERGEN_NORMALIZE.get(item, item))
        return sorted(cleaned)


class EvalTokenRequest(ProfileInput):
    pass


class UserSignup(ProfileInput):
    name: str = Field(min_length=2)
    email: str
    password: str = Field(min_length=8)

    @field_validator('email')
    @classmethod
    def clean_email(cls, value):
        value = value.strip().lower()
        if '@' not in value or '.' not in value.split('@')[-1]:
            raise ValueError('Enter a valid email address')
        return value


class UserLogin(BaseModel):
    email: str
    password: str


class CartAdd(BaseModel):
    dish_id: str
    quantity: int = Field(default=1, ge=1, le=20)


class PreviewRequest(BaseModel):
    address: str | None = None
    confirm_over_2000: bool = False


class PlaceOrderRequest(BaseModel):
    confirmation_id: str


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
