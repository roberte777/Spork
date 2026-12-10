from functools import cached_property

from fastapi import HTTPException, status
from pydantic import UUID4

from spork.repos.all_repositories import get_repositories
from spork.routes._base import BaseUserController, controller
from spork.routes._base.permissions import not_found
from spork.routes._base.routers import UserAPIRouter
from spork.schema.oauth.oauth import OAuthConnectionOut, OAuthDecisionCreate, OAuthDecisionOut, OAuthRequestOut
from spork.schema.response import ErrorResponse

from .service import OAuthRequestError, OAuthService

router = UserAPIRouter(prefix="/oauth", tags=["Users: Connected Apps"])


@controller(router)
class OAuthController(BaseUserController):
    """The approval page and Connected apps. Every signed-in user can approve apps and revoke their own."""

    @cached_property
    def service(self) -> OAuthService:
        return OAuthService(get_repositories(self.session, group_id=None, household_id=None))

    def _request_error(self, error: OAuthRequestError) -> HTTPException:
        key = "oauth.request-expired" if error.expired else "oauth.request-invalid"
        return HTTPException(status.HTTP_400_BAD_REQUEST, ErrorResponse.respond(self.t(key)))

    @router.get("/requests/{request_token}", response_model=OAuthRequestOut)
    def get_request(self, request_token: str):
        try:
            return self.service.request_details(request_token)
        except OAuthRequestError as e:
            raise self._request_error(e) from e

    @router.post("/requests/{request_token}", response_model=OAuthDecisionOut)
    def decide_request(self, request_token: str, data: OAuthDecisionCreate):
        try:
            return self.service.decide(request_token, self.user.id, data.approve)
        except OAuthRequestError as e:
            raise self._request_error(e) from e

    @router.get("/connections", response_model=list[OAuthConnectionOut])
    def get_connections(self):
        return self.service.get_connections(self.user.id)

    @router.delete("/connections/{connection_id}", response_model=OAuthConnectionOut)
    def revoke_connection(self, connection_id: UUID4):
        revoked = self.service.revoke_connection(self.user.id, connection_id)
        if revoked is None:
            raise not_found()
        return revoked
