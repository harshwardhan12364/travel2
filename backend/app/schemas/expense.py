from datetime import date

from pydantic import BaseModel, Field


class ExpenseCreate(BaseModel):
    category: str = Field(min_length=2, max_length=80)
    description: str | None = Field(default=None, max_length=240)
    amount: float = Field(gt=0)
    expense_date: date | None = None
