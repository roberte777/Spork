import { BaseAPI } from "../base/base-clients";
import type {
  OAuthConnectionOut,
  OAuthDecisionCreate,
  OAuthDecisionOut,
  OAuthRequestOut,
} from "~/lib/api/types/oauth";

const prefix = "/api/oauth";

const routes = {
  request: (requestToken: string) => `${prefix}/requests/${encodeURIComponent(requestToken)}`,
  connections: `${prefix}/connections`,
  connection: (id: string) => `${prefix}/connections/${id}`,
};

/** The OAuth approval page and the apps the current user has connected. */
export class OAuthAPI extends BaseAPI {
  // The approval page shows its own error state, so a failure needs no generic notice

  async getRequest(requestToken: string) {
    return await this.requests.get<OAuthRequestOut>(routes.request(requestToken), undefined, { suppressAlert: true });
  }

  async decide(requestToken: string, approve: boolean) {
    const payload: OAuthDecisionCreate = { approve };
    return await this.requests.post<OAuthDecisionOut>(routes.request(requestToken), payload, { suppressAlert: true });
  }

  async getConnections() {
    return await this.requests.get<OAuthConnectionOut[]>(routes.connections);
  }

  async revokeConnection(id: string) {
    return await this.requests.delete<OAuthConnectionOut>(routes.connection(id));
  }
}
