"""
FastAPI back-end:
POST /convert   (form field 'code')
Returns JSON with stdout / stderr / link.
"""
import subprocess, tempfile, pathlib, os, sys
from fastapi import FastAPI, Form
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

#Env variables 
NEO4J_HOST = os.getenv("NEO4J_HOST", "neo4j")
NEO4J_HTTP_PORT = os.getenv("NEO4J_HTTP_PORT", "7474")
NEO4J_BROWSER_HOST = os.getenv("NEO4J_BROWSER_HOST", "localhost")
NEO4J_URL = f"http://{NEO4J_BROWSER_HOST}:{NEO4J_HTTP_PORT}"
BACKEND_HOST = os.getenv("BACKEND_HOST", "localhost")
BACKEND_PORT = os.getenv("BACKEND_PORT", "8000")
BACKEND_URL = f"http://{BACKEND_HOST}:{BACKEND_PORT}"
SCRIPT = "./RVing.sh"

#ensuring NEO4J_PASSWORD is set
NEO4J_PASS = os.getenv("NEO4J_PASSWORD")
if not NEO4J_PASS:
    print("ERROR: NEO4J_PASSWORD environment variable is required!", file=sys.stderr)
    sys.exit(1)

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["POST", "GET"],
    allow_headers=["*"],
)

class CypherQuery(BaseModel):
    query: str

@app.get("/")
def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "RVing Backend",
        "neo4j_url": NEO4J_URL
    }

@app.post("/convert/")
def convert_code(code: str = Form(...)):
    with tempfile.TemporaryDirectory() as tmp:
        src = pathlib.Path(tmp) / "snippet.rs"
        src.write_text(code)

        proc = subprocess.run(
            [SCRIPT, str(src)],
            text=True,
            capture_output=True,
            env={**os.environ, "NEO4J_PASSWORD": NEO4J_PASS}
        )

        return {
            "stdout": proc.stdout,
            "stderr": proc.stderr,
            "neo4j_browser": NEO4J_URL,
            "return_code": proc.returncode
        }

@app.get("/config")
def get_config():
    """Frontend configuration endpoint"""
    return {
        "backend_url": BACKEND_URL,
        "neo4j_url": NEO4J_URL
    }

# TODO: Replace with actual neo4j query and return the result in the same format as the frontend expects
@app.post("/cypher")
def run_cypher(query: CypherQuery):
    # nodes = {}
    # edges = []
    # with driver.session() as session:
    #     result = session.run(query.query)
    #     for record in result:
    #         for value in record.values():
    #             # Node
    #             if hasattr(value, "labels"):
    #                 node_id = str(value.id)
    #                 if node_id not in nodes:
    #                     nodes[node_id] = {
    #                         "id": node_id,
    #                         "label": next(iter(value.labels), "Node"),
    #                         "title": dict(value.items())
    #                     }
    #             # Relationship
    #             elif hasattr(value, "type"):
    #                 edge = {
    #                     "id": str(value.id),
    #                     "from": str(value.start_node.id),
    #                     "to": str(value.end_node.id),
    #                     "label": value.type,
    #                     "title": dict(value.items())
    #                 }
    #                 edges.append(edge)
    # return {
    #     "nodes": list(nodes.values()),
    #     "edges": edges
    # }
    # --- STATIC DATA FOR TESTING ---
    return {
        "nodes": [
            {"id": "1", "label": "Person", "title": {"name": "Alice"}},
            {"id": "2", "label": "Person", "title": {"name": "Bob"}},
            {"id": "3", "label": "City", "title": {"name": "London"}}
        ],
        "edges": [
            {"id": "e1", "from": "1", "to": "2", "label": "KNOWS", "title": {}},
            {"id": "e2", "from": "2", "to": "3", "label": "LIVES_IN", "title": {}}
        ]
    } 