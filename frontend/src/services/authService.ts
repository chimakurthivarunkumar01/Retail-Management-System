import { apiClient } from './api';
import type {
  AdminShopItem,
  AdminUserItem,
  AuditLogItem,
  LoginPayload,
  RegisterOwnerPayload,
  SessionItem,
  ShopProfile,
  TokenPairResponse,
  UserProfile,
} from '../types/auth';

export const ACCESS_TOKEN_KEY = 'smartretail_access_token';
export const REFRESH_TOKEN_KEY = 'smartretail_refresh_token';

export function persistTokens(access: string, refresh: string): void {
  sessionStorage.setItem(ACCESS_TOKEN_KEY, access);
  sessionStorage.setItem(REFRESH_TOKEN_KEY, refresh);
}

export function clearTokens(): void {
  sessionStorage.removeItem(ACCESS_TOKEN_KEY);
  sessionStorage.removeItem(REFRESH_TOKEN_KEY);
}

export async function registerOwnerApi(payload: RegisterOwnerPayload): Promise<TokenPairResponse> {
  const { data } = await apiClient.post<TokenPairResponse>('/auth/register', payload);
  return data;
}

export async function loginApi(payload: LoginPayload): Promise<TokenPairResponse> {
  const { data } = await apiClient.post<TokenPairResponse>('/auth/login', payload);
  return data;
}

export async function fetchCurrentUserApi(): Promise<UserProfile> {
  const { data } = await apiClient.get<UserProfile>('/auth/me');
  return data;
}

export async function updateProfileApi(payload: { full_name?: string; phone?: string }): Promise<UserProfile> {
  const { data } = await apiClient.patch<UserProfile>('/auth/me', payload);
  return data;
}

export async function changePasswordApi(currentPassword: string, newPassword: string): Promise<{ message: string }> {
  const { data } = await apiClient.post('/auth/change-password', {
    current_password: currentPassword,
    new_password: newPassword,
  });
  return data;
}

export async function listSessionsApi(): Promise<SessionItem[]> {
  const { data } = await apiClient.get<SessionItem[]>('/auth/sessions');
  return data;
}

export async function revokeSessionApi(sessionId: string): Promise<{ message: string }> {
  const { data } = await apiClient.delete(`/auth/sessions/${sessionId}`);
  return data;
}

export async function logoutApi(refreshToken: string): Promise<void> {
  await apiClient.post('/auth/logout', { refresh_token: refreshToken });
}

export async function forgotPasswordApi(
  email: string
): Promise<{ message: string; dev_reset_token?: string | null }> {
  const { data } = await apiClient.post('/auth/forgot-password', { email });
  return data;
}

export async function resetPasswordApi(
  resetToken: string,
  newPassword: string
): Promise<{ message: string }> {
  const { data } = await apiClient.post('/auth/reset-password', {
    reset_token: resetToken,
    new_password: newPassword,
  });
  return data;
}

export async function listStaffApi(): Promise<UserProfile[]> {
  const { data } = await apiClient.get<UserProfile[]>('/users');
  return data;
}

export async function createStaffApi(payload: {
  full_name: string;
  email: string;
  password: string;
  role_name: string;
  phone?: string;
  branch_id?: string;
}): Promise<UserProfile> {
  const { data } = await apiClient.post<UserProfile>('/users', payload);
  return data;
}

export async function updateStaffApi(
  userId: string,
  payload: { full_name?: string; phone?: string; role_name?: string; branch_id?: string; is_active?: boolean }
): Promise<UserProfile> {
  const { data } = await apiClient.patch<UserProfile>(`/users/${userId}`, payload);
  return data;
}

export async function getCurrentShopApi(): Promise<ShopProfile> {
  const { data } = await apiClient.get<ShopProfile>('/shops/current');
  return data;
}

export async function updateCurrentShopApi(payload: Partial<ShopProfile>): Promise<ShopProfile> {
  const { data } = await apiClient.patch<ShopProfile>('/shops/current', payload);
  return data;
}

export async function getAdminOverviewApi(): Promise<{
  status: string;
  timestamp: string;
  platform_metrics: {
    total_registered_shops: number;
    active_shops: number;
    total_registered_users: number;
    active_users: number;
    data_isolation_policy: string;
  };
}> {
  const { data } = await apiClient.get('/admin/overview');
  return data;
}

export async function listAdminShopsApi(): Promise<AdminShopItem[]> {
  const { data } = await apiClient.get<AdminShopItem[]>('/admin/shops');
  return data;
}

export async function toggleAdminShopStatusApi(shopId: string, isActive: boolean): Promise<void> {
  await apiClient.patch(`/admin/shops/${shopId}/status`, { is_active: isActive });
}

export async function listAdminUsersApi(): Promise<AdminUserItem[]> {
  const { data } = await apiClient.get<AdminUserItem[]>('/admin/users');
  return data;
}

export async function toggleAdminUserStatusApi(userId: string, isActive: boolean): Promise<void> {
  await apiClient.patch(`/admin/users/${userId}/status`, { is_active: isActive });
}

export async function listAdminAuditLogsApi(): Promise<AuditLogItem[]> {
  const { data } = await apiClient.get<AuditLogItem[]>('/admin/audit-logs');
  return data;
}

export async function listShopAuditLogsApi(): Promise<AuditLogItem[]> {
  const { data } = await apiClient.get<AuditLogItem[]>('/reports/audit-logs/shop');
  return data;
}
