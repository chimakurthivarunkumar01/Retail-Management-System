export type UserRole =
  | 'super_admin'
  | 'shop_owner'
  | 'store_manager'
  | 'inventory_staff'
  | 'billing_staff';

export interface UserProfile {
  id: string;
  full_name: string;
  email: string;
  phone?: string | null;
  role: UserRole;
  permissions: string[];
  shop_id?: string | null;
  shop_name?: string | null;
  branch_id?: string | null;
  is_active: boolean;
  created_at: string;
}

export interface TokenPairResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  user: UserProfile;
}

export interface RegisterOwnerPayload {
  full_name: string;
  email: string;
  password: string;
  phone?: string;
  shop_name: string;
  business_type?: string;
  branch_name?: string;
}

export interface LoginPayload {
  email: string;
  password: string;
}

export interface ShopProfile {
  id: string;
  name: string;
  slug: string;
  business_type: string;
  currency: string;
  timezone: string;
  phone?: string | null;
  email?: string | null;
  address?: string | null;
  is_active: boolean;
  created_at: string;
}

export interface SessionItem {
  id: string;
  expires_at: string;
  revoked_at?: string | null;
  is_active: boolean;
}

export interface AuditLogItem {
  id: string;
  shop_id?: string | null;
  actor_user_id?: string | null;
  action: string;
  resource_type: string;
  resource_id?: string | null;
  after_json?: Record<string, unknown> | null;
  created_at: string;
}

export interface AdminShopItem {
  id: string;
  name: string;
  slug: string;
  business_type: string;
  is_active: boolean;
  user_count: number;
  created_at: string;
}

export interface AdminUserItem {
  id: string;
  full_name: string;
  email: string;
  role: UserRole;
  shop_id?: string | null;
  shop_name?: string | null;
  is_active: boolean;
  last_login_at?: string | null;
  created_at: string;
}
