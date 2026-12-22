from typing import TypeVar
from uuid import UUID

from sqlalchemy import Select

from app.models.base import OrganizationMixin


TenantModel = TypeVar("TenantModel", bound=OrganizationMixin)


def apply_tenant_filter(
    statement: Select,
    model: type[TenantModel],
    organization_id: UUID,
) -> Select:
    return statement.where(model.organization_id == organization_id, model.deleted_at.is_(None))
