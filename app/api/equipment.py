from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Response

from app.api.schemas import EquipmentCreate, EquipmentPatch, EquipmentRead
from app.core.security import require_api_key
from app.db.session import DatabaseSession
from app.models.equipment import Equipment
from app.repositories import equipment

router = APIRouter(prefix="/equipment", tags=["Equipment"])
EquipmentId = Annotated[int, Path(gt=0)]
protected = [Depends(require_api_key)]


@router.get("", response_model=list[EquipmentRead])
def list_all(session: DatabaseSession):
    return equipment.list_equipment(session)


@router.get("/{equipment_id}", response_model=EquipmentRead)
def get_one(equipment_id: EquipmentId, session: DatabaseSession) -> Equipment:
    record = equipment.get_equipment(session, equipment_id)
    if record is None:
        raise HTTPException(404, "Equipment not found")
    return record


@router.post("", response_model=EquipmentRead, status_code=201, dependencies=protected)
def create_one(payload: EquipmentCreate, session: DatabaseSession):
    return equipment.add_equipment(session, payload.model_dump(mode="json"))


@router.patch("/{equipment_id}", response_model=EquipmentRead, dependencies=protected)
def update_one(equipment_id: EquipmentId, payload: EquipmentPatch, session: DatabaseSession):
    record = get_one(equipment_id, session)
    return equipment.update_equipment(session, record, payload.model_dump(mode="json", exclude_unset=True))


@router.delete("/{equipment_id}", status_code=204, dependencies=protected)
def delete_one(equipment_id: EquipmentId, session: DatabaseSession):
    record = get_one(equipment_id, session)
    equipment.remove_equipment(session, record)
    return Response(status_code=204)
