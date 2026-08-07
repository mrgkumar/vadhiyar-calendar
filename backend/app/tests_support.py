from app.domain.entities import ClientCreateInput
from app.models.enums import ContactType, RecordState


def client_create_input() -> ClientCreateInput:
    return ClientCreateInput(display_name="Fictional Client", record_state=RecordState.ACTIVE, contacts=[
        {"contact_type": ContactType.PHONE, "contact_value": "9876543210", "is_primary": True, "whatsapp_enabled": True},
    ])
