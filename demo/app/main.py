import aiofiles
from sanic import Sanic, response
from sanic.request import Request
from sanic.exceptions import NotFound
from pathlib import Path

from .db import Client


app = Sanic("ArangoGraphDemo")

BASE_DIR   = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR.parent / "static"
app.static("/static", str(STATIC_DIR))


@app.listener("before_server_start")
async def setup_db(app: Sanic, _loop):
    app.ctx.client = Client()
    await app.ctx.client.connect()


@app.listener("after_server_stop")
async def close_db(app: Sanic, _loop):
    await app.ctx.client.close()


@app.get("/")
async def index(_request: Request):
    index_path = f"{STATIC_DIR}/index.html"
    async with aiofiles.open(index_path, "r") as f:
        content = await f.read()
    return response.html(content)


@app.get("/api/graphs")
async def list_graphs(_request: Request):
    db = app.ctx.client.db
    graphs = await db.graphs()
    names = [g.name for g in graphs]
    return response.json({"graphs": sorted(names)})


@app.post("/api/graphs")
async def create_graph(request: Request):
    db = app.ctx.client.db
    name = request.json["name"]
    if await db.has_graph(name):
        await db.delete_graph(name)
        await db.delete_collection(f"{name}_v", ignore_missing=True)
        await db.delete_collection(f"{name}_e", ignore_missing=True)

    graph = await db.create_graph(name)
    vcol = await graph.create_vertex_collection(f"{name}_v")
    ecol = await graph.create_edge_definition(
        f"{name}_e",
        from_vertex_collections=[vcol.name],
        to_vertex_collections=[vcol.name],
    )

    await vcol.insert_many(request.json["nodes"])
    cursor = await vcol.find({})
    async for doc in cursor:
        print(doc)
    for edge in request.json["edges"]:
        await graph.insert_edge(
            ecol.name,
            {
                "_from": f"{vcol.name}/{edge['_from']}",
                "_to": f"{vcol.name}/{edge['_to']}",
            },
        )

    return response.json({"status": "ok", "graph": name})


@app.get("/api/graphs/<name:str>")
async def get_graph(_request: Request, name: str):
    db = app.ctx.client.db

    if not await db.has_graph(name):
        raise NotFound("Graph not found")

    async with await db.collection(f"{name}_v").find({}) as cursor:
        nodes = [doc async for doc in cursor]

    async with await db.collection(f"{name}_e").find({}) as cursor:
        edges = [doc async for doc in cursor]

    cy_nodes = [{"data": {"id": n["_key"], **{k: v for k, v in n.items() if not k.startswith("_")}}} for n in nodes]
    cy_edges = [{
        "data": {
            "id": e.get("_key", f'{e["_from"]}->{e["_to"]}'),
            "source": e["_from"].split("/", 1)[1],
            "target": e["_to"].split("/", 1)[1],
            **{k: v for k, v in e.items() if not k.startswith("_")}
        }
    } for e in edges]

    return response.json({"elements": cy_nodes + cy_edges})


if __name__ == "__main__":
    # python -m app.main
    app.run(host="127.0.0.1", port=8000, dev=True)
