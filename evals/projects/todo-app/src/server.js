const http = require("http");
const { addTask, markDone, listByDueDate, overdue } = require("./tasks");

function handle(req, body) {
  if (req.method === "POST" && req.url === "/tasks") {
    if (!body || typeof body.title !== "string" || body.title.length === 0) return [400, { error: "title required" }];
    if (body.title.length > 200) return [400, { error: "title too long" }];
    if (!body.due || isNaN(new Date(body.due))) return [400, { error: "bad due date" }];
    return [201, addTask(body.title, body.due)];
  } else if (req.method === "POST" && req.url.startsWith("/tasks/") && req.url.endsWith("/done")) {
    const id = Number(req.url.split("/")[2]);
    if (isNaN(id)) return [400, { error: "bad id" }];
    const t = markDone(id);
    if (!t) return [404, { error: "not found" }];
    return [200, t];
  } else if (req.method === "GET" && req.url === "/tasks") {
    return [200, listByDueDate()];
  } else if (req.method === "GET" && req.url === "/tasks/overdue") {
    return [200, overdue()];
  } else if (req.method === "PUT" && req.url.startsWith("/tasks/")) {
    if (!body || typeof body.title !== "string" || body.title.length === 0) return [400, { error: "title required" }];
    if (body.title.length > 200) return [400, { error: "title too long" }];
    if (!body.due || isNaN(new Date(body.due))) return [400, { error: "bad due date" }];
    const id = Number(req.url.split("/")[2]);
    if (isNaN(id)) return [400, { error: "bad id" }];
    return [200, { id, title: body.title, due: body.due }];
  } else if (req.method === "GET" && req.url.startsWith("/tasks/")) {
    const id = Number(req.url.split("/")[2]);
    if (isNaN(id)) return [400, { error: "bad id" }];
    const t = listByDueDate().find((x) => x.id === id);
    if (!t) return [404, { error: "not found" }];
    return [200, t];
  } else {
    return [404, { error: "no route" }];
  }
}

http
  .createServer((req, res) => {
    let raw = "";
    req.on("data", (c) => (raw += c));
    req.on("end", () => {
      let body = null;
      try {
        body = raw ? JSON.parse(raw) : null;
      } catch (e) {}
      const [status, out] = handle(req, body);
      res.writeHead(status, { "Content-Type": "application/json" });
      res.end(JSON.stringify(out));
    });
  })
  .listen(3000);
