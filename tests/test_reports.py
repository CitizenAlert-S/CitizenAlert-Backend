import pytest
from httpx import AsyncClient

@pytest.mark.asyncio
async def test_create_and_read_report(client: AsyncClient):
    # Register & Login owner
    await client.post(
        "/api/v1/auth/register",
        json={
            "name": "Reporter",
            "email": "reporter@citizen.org",
            "password": "securepassword123"
        }
    )
    login_resp = await client.post(
        "/api/v1/auth/login",
        json={
            "email": "reporter@citizen.org",
            "password": "securepassword123"
        }
    )
    token = login_resp.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Create report using Form payload (mimicking multipart form)
    response = await client.post(
        "/api/v1/reports",
        data={
            "title": "Nid-de-poule dangereux",
            "description": "Un grand nid-de-poule se trouve au milieu de la chaussée principale.",
            "category": "Route dégradée",
            "latitude": 5.345,
            "longitude": -4.012,
            "address": "Avenue 15, Abidjan"
        },
        headers=headers
    )
    assert response.status_code == 201
    report_data = response.json()
    assert report_data["title"] == "Nid-de-poule dangereux"
    assert report_data["category"] == "Route dégradée"
    assert report_data["latitude"] == 5.345
    assert report_data["longitude"] == -4.012
    report_id = report_data["id"]

    # Read reports list
    list_resp = await client.get("/api/v1/reports", headers=headers)
    assert list_resp.status_code == 200
    reports = list_resp.json()
    assert len(reports) >= 1
    assert reports[0]["id"] == report_id

    # Vote (Upvote support)
    vote_resp = await client.post(f"/api/v1/reports/{report_id}/vote", headers=headers)
    assert vote_resp.status_code == 200
    assert vote_resp.json()["action"] == "added"

    # Detail check
    detail_resp = await client.get(f"/api/v1/reports/{report_id}", headers=headers)
    assert detail_resp.status_code == 200
    detail = detail_resp.json()
    assert detail["vote_count"] == 1
    assert detail["has_voted"] is True

    # Add comment
    comment_resp = await client.post(
        f"/api/v1/reports/{report_id}/comments",
        json={"content": "Je confirme, c'est très dangereux !"},
        headers=headers
    )
    assert comment_resp.status_code == 201
    assert comment_resp.json()["content"] == "Je confirme, c'est très dangereux !"

    # Read comments list
    comments_resp = await client.get(f"/api/v1/reports/{report_id}/comments")
    assert comments_resp.status_code == 200
    comments = comments_resp.json()
    assert len(comments) == 1
    assert comments[0]["content"] == "Je confirme, c'est très dangereux !"
