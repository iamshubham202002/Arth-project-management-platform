export function StatusBadge({ status }) {
  let cls = "badge badge-todo";
  if (status === "In Progress") cls = "badge badge-in-progress";
  else if (status === "Completed") cls = "badge badge-completed";
  return <span className={cls}>{status}</span>;
}

export function PriorityBadge({ priority }) {
  let cls = "badge badge-medium";
  if (priority === "Low") cls = "badge badge-low";
  else if (priority === "High") cls = "badge badge-high";
  return <span className={cls}>{priority}</span>;
}
