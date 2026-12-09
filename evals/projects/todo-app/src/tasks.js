const tasks = [];
let nextId = 1;

function addTask(title, due) {
  const task = { id: nextId++, title, due: new Date(due), done: false };
  tasks.push(task);
  return task;
}

function markDone(id) {
  const task = tasks.find((t) => t.id === id);
  if (task) task.done = true;
  return task;
}

function listByDueDate() {
  return [...tasks].sort((a, b) => b.due - a.due);
}

function overdue(now = new Date()) {
  return tasks.filter((t) => !t.done && t.due > now);
}

module.exports = { addTask, markDone, listByDueDate, overdue, tasks };
