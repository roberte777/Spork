import { BaseAPI } from "../base/base-clients";
import type {
  GatheringAudienceMember,
  GatheringCreate,
  GatheringItemAssign,
  GatheringItemCreate,
  GatheringItemOut,
  GatheringItemUpdate,
  GatheringOut,
  GatheringRecipeUsage,
  GatheringSummary,
  GatheringUpdate,
} from "~/lib/api/types/household";

const prefix = "/api/households/gatherings";

const routes = {
  gatherings: prefix,
  gathering: (id: string) => `${prefix}/${id}`,
  audience: (id: string) => `${prefix}/${id}/audience`,
  items: (id: string) => `${prefix}/${id}/items`,
  item: (id: string, itemId: string) => `${prefix}/${id}/items/${itemId}`,
  itemAssignee: (id: string, itemId: string) => `${prefix}/${id}/items/${itemId}/assignee`,
  recipeUsage: (recipeId: string) => `${prefix}/recipe-usage/${recipeId}`,
};

/** Gatherings and their items. The server decides who may see and change each one. */
export class GatheringsAPI extends BaseAPI {
  async getAll() {
    return await this.requests.get<GatheringSummary[]>(routes.gatherings);
  }

  async getOne(id: string) {
    return await this.requests.get<GatheringOut>(routes.gathering(id));
  }

  async createOne(payload: GatheringCreate) {
    return await this.requests.post<GatheringOut>(routes.gatherings, payload);
  }

  async updateOne(id: string, payload: GatheringUpdate) {
    return await this.requests.put<GatheringOut, GatheringUpdate>(routes.gathering(id), payload);
  }

  async deleteOne(id: string) {
    return await this.requests.delete<GatheringOut>(routes.gathering(id));
  }

  async getAudience(id: string) {
    return await this.requests.get<GatheringAudienceMember[]>(routes.audience(id));
  }

  async addItem(id: string, payload: GatheringItemCreate) {
    return await this.requests.post<GatheringItemOut>(routes.items(id), payload);
  }

  async updateItem(id: string, itemId: string, payload: GatheringItemUpdate) {
    return await this.requests.put<GatheringItemOut, GatheringItemUpdate>(routes.item(id, itemId), payload);
  }

  async assignItem(id: string, itemId: string, userId: string | null) {
    return await this.requests.put<GatheringItemOut, GatheringItemAssign>(routes.itemAssignee(id, itemId), { userId });
  }

  async deleteItem(id: string, itemId: string) {
    return await this.requests.delete<GatheringItemOut>(routes.item(id, itemId));
  }

  /** How many gatherings in the group would lose an item if the recipe were deleted */
  async getRecipeUsage(recipeId: string) {
    return await this.requests.get<GatheringRecipeUsage>(routes.recipeUsage(recipeId));
  }
}
