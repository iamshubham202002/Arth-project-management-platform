from functools import lru_cache
from pathlib import Path
from typing import Any, Callable, Dict, Optional

import yaml
from sqlalchemy.orm import Session

from app.authorization.authorization_errors import AuthorizationDeniedError
from app.authorization.project_policies import is_project_member, is_project_owner
from app.authorization.task_policies import (
    is_task_assignee,
    is_task_creator,
    is_task_project_member,
    is_task_project_owner,
    task_has_assignee,
    task_required_info_complete,
    task_status_is_todo,
)
from app.models.user import User

POLICY_FILE = Path(__file__).resolve().parent / "policies.yaml"

ConditionEvaluator = Callable[[User, Any, Optional[Session], Optional[Dict[str, Any]]], bool]

CONDITION_REGISTRY: Dict[str, ConditionEvaluator] = {
    "is_project_member": lambda user, res, db, ctx: is_project_member(user, res, db=db),
    "is_project_owner": lambda user, res, db, ctx: is_project_owner(user, res),
    "is_task_project_member": lambda user, res, db, ctx: is_task_project_member(user, res, db=db),
    "is_task_project_owner": lambda user, res, db, ctx: is_task_project_owner(user, res, db=db),
    "is_task_creator": lambda user, res, db, ctx: is_task_creator(user, res),
    "is_task_assignee": lambda user, res, db, ctx: is_task_assignee(user, res),
    "task_status_is_todo": lambda user, res, db, ctx: task_status_is_todo(res),
    "task_has_assignee": lambda user, res, db, ctx: task_has_assignee(res, context=ctx),
    "task_required_info_complete": lambda user, res, db, ctx: task_required_info_complete(
        res, context=ctx
    ),
}


@lru_cache
def load_policies(policy_path: Path = POLICY_FILE) -> Dict[str, Any]:
    """Load PBAC policy definitions from YAML configuration."""
    with policy_path.open("r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh) or {}
    return data.get("policies", {})


def evaluate_policy(
    user: User,
    action: str,
    resource: Any,
    db: Optional[Session] = None,
    context: Optional[Dict[str, Any]] = None,
) -> tuple[bool, Optional[dict[str, Any]]]:
    """Evaluate a PBAC policy and return (allowed, policy_definition)."""
    policies = load_policies()
    policy = policies.get(action)
    if policy is None:
        raise AuthorizationDeniedError(
            message=f"Unknown authorization action: {action}",
            policy_name=action,
            status_code=403,
        )

    if user is None or resource is None:
        return False, policy

    conditions = policy.get("conditions", [])
    match_mode = policy.get("match", "all")

    results = []
    for cond_name in conditions:
        evaluator = CONDITION_REGISTRY.get(cond_name)
        if evaluator is None:
            raise AuthorizationDeniedError(
                message=f"Misconfigured policy condition: {cond_name}",
                policy_name=policy.get("name", action),
                status_code=500,
            )
        results.append(bool(evaluator(user, resource, db, context)))

    if match_mode == "any":
        allowed = any(results)
    else:
        allowed = all(results)

    if policy.get("effect", "allow") == "deny":
        allowed = not allowed

    return allowed, policy


def authorize(
    user: User,
    action: str,
    resource: Any,
    db: Optional[Session] = None,
    context: Optional[Dict[str, Any]] = None,
) -> bool:
    """
    Centralized PBAC entry point: authorize(user, action, resource).

    Evaluates the configured policy for `action` against `user` and `resource`.
    Raises AuthorizationDeniedError if denied; returns True if allowed.
    """
    allowed, policy = evaluate_policy(
        user=user,
        action=action,
        resource=resource,
        db=db,
        context=context,
    )
    if not allowed:
        policy_name = policy.get("name", action) if policy else action
        deny_status = policy.get("deny_status", 403) if policy else 403
        deny_message = (
            policy.get("deny_message", "Access denied") if policy else "Access denied"
        )
        details: Optional[dict[str, Any]] = None
        if action == "task:complete":
            missing = []
            if not task_has_assignee(resource, context=context):
                missing.append("assignee")
            if not task_required_info_complete(resource, context=context):
                missing.append("required task information (title, description, priority, due_date)")
            details = {"missing_requirements": missing}

        raise AuthorizationDeniedError(
            message=deny_message,
            policy_name=policy_name,
            status_code=deny_status,
            details=details,
        )

    return True
