from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class MealLogCreate(BaseModel):
    meal_type: str
    food_name: str
    serving_size: str
    preparation: Optional[str] = None

    glycemic_index: Optional[int] = None
    glycemic_load: Optional[float] = None


class MealLogResponse(MealLogCreate):
    created_at: datetime
