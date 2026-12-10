/* tslint:disable */
/* eslint-disable */
/**
/* This file was automatically generated from pydantic models by running pydantic2ts.
/* Do not modify it by hand - just update the pydantic models and then re-run the script
*/

export interface OAuthAccessTokenOut {
  tokenHash: string;
  grantId: string;
  refreshTokenId?: string | null;
  expiresAt: string;
  id: string;
  grant: OAuthGrantOut;
}
export interface OAuthGrantOut {
  userId: string;
  clientId: string;
  approvedAt: string;
  lastUsedAt?: string | null;
  id: string;
  client: OAuthClientOut;
}
export interface OAuthClientOut {
  clientId: string;
  clientSecretHash?: string | null;
  clientName?: string | null;
  redirectUris: string[];
  clientMetadata: {
    [k: string]: unknown;
  };
  createdAt?: string | null;
}
export interface OAuthAccessTokenSave {
  tokenHash: string;
  grantId: string;
  refreshTokenId?: string | null;
  expiresAt: string;
}
export interface OAuthAuthorizationCodeOut {
  codeHash: string;
  grantId: string;
  redirectUri: string;
  redirectUriProvidedExplicitly: boolean;
  codeChallenge: string;
  scopes: string;
  resource?: string | null;
  expiresAt: string;
  id: string;
  grant: OAuthGrantOut;
}
export interface OAuthAuthorizationCodeSave {
  codeHash: string;
  grantId: string;
  redirectUri: string;
  redirectUriProvidedExplicitly: boolean;
  codeChallenge: string;
  scopes: string;
  resource?: string | null;
  expiresAt: string;
}
export interface OAuthClientSave {
  clientId: string;
  clientSecretHash?: string | null;
  clientName?: string | null;
  redirectUris: string[];
  clientMetadata: {
    [k: string]: unknown;
  };
}
export interface OAuthConnectionOut {
  id: string;
  clientName: string;
  approvedAt: string;
  lastUsedAt: string | null;
}
export interface OAuthDecisionCreate {
  approve: boolean;
}
export interface OAuthDecisionOut {
  redirectUrl: string;
}
export interface OAuthGrantSave {
  userId: string;
  clientId: string;
  approvedAt: string;
  lastUsedAt?: string | null;
}
export interface OAuthRefreshTokenOut {
  tokenHash: string;
  grantId: string;
  lastUsedAt: string;
  consumedAt?: string | null;
  id: string;
  grant: OAuthGrantOut;
}
export interface OAuthRefreshTokenSave {
  tokenHash: string;
  grantId: string;
  lastUsedAt: string;
  consumedAt?: string | null;
}
export interface OAuthRequestOut {
  clientName: string;
  redirectHost: string;
}
export interface SporkOutModel {}
