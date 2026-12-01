from app.tests.conftest import register_and_login


def test_task_lifecycle_pbac_search_filter_pagination_and_dashboard(client):
    owner = register_and_login(client, name="Owner", email="t_owner@example.com")
    member_a = register_and_login(client, name="Member A", email="t_member_a@example.com")
    member_b = register_and_login(client, name="Member B", email="t_member_b@example.com")
    outsider = register_and_login(client, name="Outsider", email="t_outsider@example.com")

    # Owner creates project & adds Member A and Member B
    p_res = client.post(
        "/api/projects",
        headers=owner["headers"],
        json={"name": "Phoenix", "description": "Delivery"},
    )
    project_id = p_res.json()["data"]["id"]

    for u in (member_a, member_b):
        client.post(
            f"/api/projects/{project_id}/members",
            headers=owner["headers"],
            json={"user_id": u["user"]["id"]},
        )

    # Outsider cannot create task
    assert (
        client.post(
            f"/api/projects/{project_id}/tasks",
            headers=outsider["headers"],
            json={"title": "Sneaky Task", "priority": "High"},
        ).status_code
        == 403
    )

    # Member A creates a task without description/due_date/assignee
    t1_res = client.post(
        f"/api/projects/{project_id}/tasks",
        headers=member_a["headers"],
        json={"title": "Implement OAuth", "priority": "High"},
    )
    assert t1_res.status_code == 201
    t1_id = t1_res.json()["data"]["id"]
    assert t1_res.json()["data"]["status"] == "Todo"

    # Cannot mark Completed without assignee and required fields
    comp_fail = client.patch(
        f"/api/tasks/{t1_id}",
        headers=member_a["headers"],
        json={"status": "Completed"},
    )
    assert comp_fail.status_code == 422

    # Assign to Member B and fill required info
    upd_res = client.patch(
        f"/api/tasks/{t1_id}",
        headers=member_a["headers"],
        json={
            "assignee_id": member_b["user"]["id"],
            "description": "Configure OAuth providers and callbacks",
            "due_date": "2026-12-25T18:00:00Z",
            "status": "In Progress",
        },
    )
    assert upd_res.status_code == 200
    assert upd_res.json()["data"]["status"] == "In Progress"

    # Unrelated member (owner, who is neither creator nor assignee) cannot update task
    assert (
        client.patch(
            f"/api/tasks/{t1_id}",
            headers=owner["headers"],
            json={"title": "Hijacked"},
        ).status_code
        == 403
    )

    # Owner cannot delete task because status is In Progress
    assert client.delete(f"/api/tasks/{t1_id}", headers=owner["headers"]).status_code == 403

    # Assignee (Member B) marks task Completed
    comp_ok = client.patch(
        f"/api/tasks/{t1_id}",
        headers=member_b["headers"],
        json={"status": "Completed"},
    )
    assert comp_ok.status_code == 200
    assert comp_ok.json()["data"]["status"] == "Completed"

    # Create additional tasks for search, filtering, pagination, and deletion tests
    t2_res = client.post(
        f"/api/projects/{project_id}/tasks",
        headers=member_a["headers"],
        json={
            "title": "Database Indexing",
            "description": "Add indexes for task queries",
            "priority": "Medium",
            "assignee_id": member_a["user"]["id"],
            "due_date": "2026-12-20T18:00:00Z",
        },
    )
    t2_id = t2_res.json()["data"]["id"]

    client.post(
        f"/api/projects/{project_id}/tasks",
        headers=member_b["headers"],
        json={
            "title": "Docker Compose Setup",
            "description": "Containerize API and frontend",
            "priority": "High",
        },
    )

    # Search, filters, and pagination
    search_res = client.get(
        "/api/tasks?search=Database&priority=Medium&status=Todo",
        headers=member_b["headers"],
    )
    assert search_res.status_code == 200
    assert search_res.json()["data"]["total_records"] == 1
    assert search_res.json()["data"]["tasks"][0]["id"] == t2_id

    page_res = client.get(
        f"/api/projects/{project_id}/tasks?page=1&limit=2",
        headers=owner["headers"],
    )
    assert page_res.status_code == 200
    page_data = page_res.json()["data"]
    assert len(page_data["tasks"]) == 2
    assert page_data["total_records"] == 3
    assert page_data["total_pages"] == 2

    # Outsider search returns zero tasks
    outsider_tasks = client.get("/api/tasks", headers=outsider["headers"]).json()["data"]
    assert outsider_tasks["total_records"] == 0

    # Dashboard stats check
    owner_stats = client.get("/api/dashboard/stats", headers=owner["headers"]).json()["data"]
    assert owner_stats["total_projects"] == 1
    assert owner_stats["active_projects"] == 1
    assert owner_stats["total_tasks"] == 3
    assert owner_stats["completed_tasks"] == 1
    assert owner_stats["pending_tasks"] == 2

    outsider_stats = client.get("/api/dashboard/stats", headers=outsider["headers"]).json()["data"]
    assert outsider_stats["total_projects"] == 0
    assert outsider_stats["total_tasks"] == 0

    # Non-owner cannot delete Todo task; owner CAN delete Todo task
    assert client.delete(f"/api/tasks/{t2_id}", headers=member_a["headers"]).status_code == 403
    assert client.delete(f"/api/tasks/{t2_id}", headers=owner["headers"]).status_code == 200
