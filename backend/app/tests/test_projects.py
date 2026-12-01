from app.tests.conftest import register_and_login


def test_project_crud_and_membership_pbac(client):
    owner = register_and_login(client, name="Owner", email="p_owner@example.com")
    member = register_and_login(client, name="Member", email="p_member@example.com")
    outsider = register_and_login(client, name="Outsider", email="p_outsider@example.com")

    # Create project
    create_res = client.post(
        "/api/projects",
        headers=owner["headers"],
        json={"name": "Alpha", "description": "Core platform"},
    )
    assert create_res.status_code == 201
    project = create_res.json()["data"]
    project_id = project["id"]
    assert project["owner_id"] == owner["user"]["id"]
    assert project["member_count"] == 1

    # Listing only shows projects where user is a member
    assert len(client.get("/api/projects", headers=owner["headers"]).json()["data"]) == 1
    assert len(client.get("/api/projects", headers=outsider["headers"]).json()["data"]) == 0

    # Outsider cannot view project
    assert client.get(f"/api/projects/{project_id}", headers=outsider["headers"]).status_code == 403

    # Non-owner cannot add members
    assert (
        client.post(
            f"/api/projects/{project_id}/members",
            headers=outsider["headers"],
            json={"email": member["user"]["email"]},
        ).status_code
        == 403
    )

    # Owner adds member by email
    add_res = client.post(
        f"/api/projects/{project_id}/members",
        headers=owner["headers"],
        json={"email": member["user"]["email"]},
    )
    assert add_res.status_code == 201

    # Duplicate membership rejected
    dup_res = client.post(
        f"/api/projects/{project_id}/members",
        headers=owner["headers"],
        json={"user_id": member["user"]["id"]},
    )
    assert dup_res.status_code == 409

    # Member can now view project
    view_res = client.get(f"/api/projects/{project_id}", headers=member["headers"])
    assert view_res.status_code == 200
    assert view_res.json()["data"]["member_count"] == 2

    # Member (non-owner) cannot update or delete project
    assert (
        client.put(
            f"/api/projects/{project_id}",
            headers=member["headers"],
            json={"name": "Hacked"},
        ).status_code
        == 403
    )
    assert client.delete(f"/api/projects/{project_id}", headers=member["headers"]).status_code == 403

    # Owner can update project
    upd_res = client.put(
        f"/api/projects/{project_id}",
        headers=owner["headers"],
        json={"name": "Alpha v2", "description": "Updated"},
    )
    assert upd_res.status_code == 200
    assert upd_res.json()["data"]["name"] == "Alpha v2"

    # Owner cannot remove themselves
    assert (
        client.delete(
            f"/api/projects/{project_id}/members/{owner['user']['id']}",
            headers=owner["headers"],
        ).status_code
        == 400
    )

    # Owner removes member
    rem_res = client.delete(
        f"/api/projects/{project_id}/members/{member['user']['id']}",
        headers=owner["headers"],
    )
    assert rem_res.status_code == 200
    assert client.get(f"/api/projects/{project_id}", headers=member["headers"]).status_code == 403

    # Owner deletes project
    del_res = client.delete(f"/api/projects/{project_id}", headers=owner["headers"])
    assert del_res.status_code == 200
    assert client.get(f"/api/projects/{project_id}", headers=owner["headers"]).status_code == 404
