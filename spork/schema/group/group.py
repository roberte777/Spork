from pydantic import UUID4

from spork.schema._spork import SporkModel

from .ai_providers import AIProviderSettingsUpdate
from .group_preferences import GroupPreferencesUpdate


class GroupAdminUpdate(SporkModel):
    id: UUID4
    name: str
    preferences: GroupPreferencesUpdate | None = None
    ai_provider_settings: AIProviderSettingsUpdate | None = None
