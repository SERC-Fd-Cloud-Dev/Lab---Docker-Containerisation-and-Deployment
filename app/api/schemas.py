from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints, model_validator

from app.models.equipment import EquipmentStatus

Label = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]


class EquipmentCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: Label
    location: Label
    status: EquipmentStatus


class EquipmentPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: Label | None = None
    location: Label | None = None
    status: EquipmentStatus | None = None

    @model_validator(mode="after")
    def validate_changes(self):
        if not self.model_fields_set or any(
            getattr(self, name) is None for name in self.model_fields_set
        ):
            raise ValueError("Supply at least one non-null change")
        return self


class EquipmentRead(EquipmentCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int
