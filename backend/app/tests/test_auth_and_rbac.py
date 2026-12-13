from fastapi.testclient import TestClient

from app.api.deps import get_auth_service
from app.main import app
from app.repositories.auth_repository import InMemoryAuthRepository
from app.services.auth_service import AuthService


def _make_client():
    repo = InMemoryAuthRepository()
    service = AuthService(repo)
    app.dependency_overrides[get_auth_service] = lambda: service
    return TestClient(app), repo


def test_owner_registration_login_refresh_and_logout() -> None:
    client, _ = _make_client()
    try:
        reg = client.post(
            "/api/auth/register",
            json={
                "full_name": "Aarav Sharma",
                "email": "aarav@freshmart.in",
                "password": "StrongPassword123!",
                "shop_name": "FreshMart Superstore",
                "business_type": "supermarket",
                "branch_name": "Banjara Hills Main",
            },
        )
        assert reg.status_code == 201, reg.text
        reg_data = reg.json()
        assert reg_data["user"]["role"] == "shop_owner"
        assert reg_data["user"]["shop_name"] == "FreshMart Superstore"
        access_token = reg_data["access_token"]
        refresh_token = reg_data["refresh_token"]

        # Duplicate email rejected
        dup = client.post(
            "/api/auth/register",
            json={
                "full_name": "Duplicate Owner",
                "email": "aarav@freshmart.in",
                "password": "StrongPassword123!",
                "shop_name": "Another Shop",
            },
        )
        assert dup.status_code == 409

        # /api/auth/me with access token
        me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {access_token}"})
        assert me.status_code == 200
        assert me.json()["email"] == "aarav@freshmart.in"

        # Invalid password rejected
        bad_login = client.post(
            "/api/auth/login",
            json={"email": "aarav@freshmart.in", "password": "WrongPassword!"},
        )
        assert bad_login.status_code == 401

        # Refresh token rotates and invalidates previous token
        refreshed = client.post("/api/auth/refresh", json={"refresh_token": refresh_token})
        assert refreshed.status_code == 200
        new_refresh = refreshed.json()["refresh_token"]
        assert new_refresh != refresh_token

        replay = client.post("/api/auth/refresh", json={"refresh_token": refresh_token})
        assert replay.status_code == 401

        # Logout revokes active refresh token
        logout_resp = client.post("/api/auth/logout", json={"refresh_token": new_refresh})
        assert logout_resp.status_code == 200
        post_logout = client.post("/api/auth/refresh", json={"refresh_token": new_refresh})
        assert post_logout.status_code == 401
    finally:
        app.dependency_overrides.clear()


def test_password_reset_flow() -> None:
    client, _ = _make_client()
    try:
        reg = client.post(
            "/api/auth/register",
            json={
                "full_name": "Priya Nair",
                "email": "priya@greenbasket.in",
                "password": "OldPassword123!",
                "shop_name": "GreenBasket",
            },
        )
        assert reg.status_code == 201
        old_refresh = reg.json()["refresh_token"]

        forgot = client.post("/api/auth/forgot-password", json={"email": "priya@greenbasket.in"})
        assert forgot.status_code == 200
        reset_token = forgot.json()["dev_reset_token"]
        assert reset_token

        reset = client.post(
            "/api/auth/reset-password",
            json={"reset_token": reset_token, "new_password": "NewSecurePassword456!"},
        )
        assert reset.status_code == 200

        # Old refresh token revoked after password reset
        assert client.post("/api/auth/refresh", json={"refresh_token": old_refresh}).status_code == 401

        # Login succeeds with new password
        login = client.post(
            "/api/auth/login",
            json={"email": "priya@greenbasket.in", "password": "NewSecurePassword456!"},
        )
        assert login.status_code == 200
    finally:
        app.dependency_overrides.clear()


def test_rbac_and_multi_shop_isolation() -> None:
    client, _ = _make_client()
    try:
        # Register Shop A Owner
        shop_a = client.post(
            "/api/auth/register",
            json={
                "full_name": "Owner A",
                "email": "ownera@shopa.in",
                "password": "PasswordA123!",
                "shop_name": "Shop Alpha",
            },
        ).json()
        token_a = shop_a["access_token"]

        # Register Shop B Owner
        shop_b = client.post(
            "/api/auth/register",
            json={
                "full_name": "Owner B",
                "email": "ownerb@shopb.in",
                "password": "PasswordB123!",
                "shop_name": "Shop Beta",
            },
        ).json()
        token_b = shop_b["access_token"]

        # Owner A creates a billing staff member
        create_staff = client.post(
            "/api/users",
            headers={"Authorization": f"Bearer {token_a}"},
            json={
                "full_name": "Cashier One",
                "email": "cashier@shopa.in",
                "password": "CashierPassword123!",
                "role_name": "billing_staff",
            },
        )
        assert create_staff.status_code == 201
        assert create_staff.json()["shop_id"] == shop_a["user"]["shop_id"]

        # Multi-shop isolation: Owner B only sees Shop B users, never Shop A staff
        list_b = client.get("/api/users", headers={"Authorization": f"Bearer {token_b}"})
        assert list_b.status_code == 200
        emails_b = [u["email"] for u in list_b.json()]
        assert emails_b == ["ownerb@shopb.in"]

        # RBAC check: billing_staff cannot list or create staff users
        cashier_login = client.post(
            "/api/auth/login",
            json={"email": "cashier@shopa.in", "password": "CashierPassword123!"},
        ).json()
        cashier_token = cashier_login["access_token"]

        forbidden_list = client.get("/api/users", headers={"Authorization": f"Bearer {cashier_token}"})
        assert forbidden_list.status_code == 403

        forbidden_create = client.post(
            "/api/users",
            headers={"Authorization": f"Bearer {cashier_token}"},
            json={
                "full_name": "Unauthorized Staff",
                "email": "hack@shopa.in",
                "password": "Password123!",
                "role_name": "inventory_staff",
            },
        )
        assert forbidden_create.status_code == 403
    finally:
        app.dependency_overrides.clear()
