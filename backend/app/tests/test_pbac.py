from datetime import datetime, timezone

import pytest

from app.authorization import AuthorizationDeniedError, authorize
from app.core.security import hash_password
from app.models.project import Project
from app.models.project_member import ProjectMember
from app.models.task import Task, TaskPriority, TaskStatus
from app.models.user import User


def _seed_pbac_fixtures(db_session):
    owner = User(name="Owner", email="owner@pbac.test", password_hash=hash_password("Pass1234"))
    member_creator = User(
        name="Creator", email="creator@pbac.test", password_hash=hash_password("Pass1234")
    )
    member_assignee = User(
        name="Assignee", email="assignee@pbac.test", password_hash=hash_password("Pass1234")
    )
    member_other = User(
        name="Other Member", email="other@pbac.test", password_hash=hash_password("Pass1234")
    )
    outsider = User(
        name="Outsider", email="outsider@pbac.test", password_hash=hash_password("Pass1234")
    )
    db_session.add_all([owner, member_creator, member_assignee, member_other, outsider])
    db_session.flush()

    project = Project(name="PBAC Project", description="Policy tests", owner_id=owner.id)
    db_session.add(project)
    db_session.flush()

    db_session.add_all(
        [
            ProjectMember(project_id=project.id, user_id=owner.id),
            ProjectMember(project_id=project.id, user_id=member_creator.id),
            ProjectMember(project_id=project.id, user_id=member_assignee.id),
            ProjectMember(project_id=project.id, user_id=member_other.id),
        ]
    )
    db_session.flush()

    todo_task = Task(
        project_id=project.id,
        title="Todo Task",
        description="Complete spec",
        created_by=member_creator.id,
        assignee_id=member_assignee.id,
        priority=TaskPriority.HIGH.value,
        status=TaskStatus.TODO.value,
        due_date=datetime(2026, 12, 31, tzinfo=timezone.utc),
    )
    in_progress_task = Task(
        project_id=project.id,
        title="In Progress Task",
        description="Working",
        created_by=member_creator.id,
        assignee_id=member_assignee.id,
        priority=TaskPriority.MEDIUM.value,
        status=TaskStatus.IN_PROGRESS.value,
        due_date=datetime(2026, 12, 31, tzinfo=timezone.utc),
    )
    unassigned_task = Task(
        project_id=project.id,
        title="Unassigned Task",
        description="Has description",
        created_by=member_creator.id,
        assignee_id=None,
        priority=TaskPriority.LOW.value,
        status=TaskStatus.TODO.value,
        due_date=datetime(2026, 12, 31, tzinfo=timezone.utc),
    )
    incomplete_task = Task(
        project_id=project.id,
        title="Incomplete Task",
        description=None,
        created_by=member_creator.id,
        assignee_id=member_assignee.id,
        priority=TaskPriority.LOW.value,
        status=TaskStatus.TODO.value,
        due_date=None,
    )
    db_session.add_all([todo_task, in_progress_task, unassigned_task, incomplete_task])
    db_session.commit()

    return {
        "owner": owner,
        "creator": member_creator,
        "assignee": member_assignee,
        "other_member": member_other,
        "outsider": outsider,
        "project": project,
        "todo_task": todo_task,
        "in_progress_task": in_progress_task,
        "unassigned_task": unassigned_task,
        "incomplete_task": incomplete_task,
    }


def test_pbac_project_policies(db_session):
    data = _seed_pbac_fixtures(db_session)
    project = data["project"]

    # Policy 1: Project Visibility
    assert authorize(data["other_member"], "project:view", project, db=db_session) is True
    with pytest.raises(AuthorizationDeniedError):
        authorize(data["outsider"], "project:view", project, db=db_session)

    # Policy 2: Project Update
    assert authorize(data["owner"], "project:update", project, db=db_session) is True
    with pytest.raises(AuthorizationDeniedError):
        authorize(data["other_member"], "project:update", project, db=db_session)

    # Policy 3: Project Delete
    assert authorize(data["owner"], "project:delete", project, db=db_session) is True
    with pytest.raises(AuthorizationDeniedError):
        authorize(data["other_member"], "project:delete", project, db=db_session)


def test_pbac_task_policies(db_session):
    data = _seed_pbac_fixtures(db_session)
    project = data["project"]
    todo_task = data["todo_task"]
    in_progress_task = data["in_progress_task"]

    # Policy 4: Task Creation
    assert authorize(data["other_member"], "task:create", project, db=db_session) is True
    with pytest.raises(AuthorizationDeniedError):
        authorize(data["outsider"], "task:create", project, db=db_session)

    # Policy 5: Task Update (creator OR assignee only)
    assert authorize(data["creator"], "task:update", todo_task, db=db_session) is True
    assert authorize(data["assignee"], "task:update", todo_task, db=db_session) is True
    with pytest.raises(AuthorizationDeniedError):
        authorize(data["other_member"], "task:update", todo_task, db=db_session)
    with pytest.raises(AuthorizationDeniedError):
        authorize(data["outsider"], "task:update", todo_task, db=db_session)

    # Policy 6: Task Delete (status == Todo AND owner)
    assert authorize(data["owner"], "task:delete", todo_task, db=db_session) is True
    with pytest.raises(AuthorizationDeniedError):
        authorize(data["owner"], "task:delete", in_progress_task, db=db_session)
    with pytest.raises(AuthorizationDeniedError):
        authorize(data["creator"], "task:delete", todo_task, db=db_session)

    # Policy 7: Task Completion (has assignee AND all required task info)
    assert authorize(data["assignee"], "task:complete", todo_task, db=db_session) is True
    with pytest.raises(AuthorizationDeniedError) as exc_no_assignee:
        authorize(data["creator"], "task:complete", data["unassigned_task"], db=db_session)
    assert exc_no_assignee.value.status_code == 422

    with pytest.raises(AuthorizationDeniedError) as exc_incomplete:
        authorize(data["assignee"], "task:complete", data["incomplete_task"], db=db_session)
    assert exc_incomplete.value.status_code == 422
