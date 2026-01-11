

# TECH-NOTE: MCP Integration in Purpella

##  What is MCP?

MCP (Model Context Protocol) is a structured communication protocol that allows Purpella to offload specific queries (e.g., HR or calendar questions) to specialized services.

## Architecture

- **MCP Client**: Located inside the Flask `/ask` endpoint.
- **MCP Server**: A FastAPI server that listens for structured JSON queries and returns structured data.
- **Database**: PostgreSQL stores leave data accessed by the server.

##  Request Flow

1. User asks: "When is Sarah Lee on leave next week?"
2. LLM converts this to MCP JSON payload.
3. Flask sends POST request to `http://localhost:8000/mcp`.
4. FastAPI MCP server queries PostgreSQL.
5. Server returns structured JSON.
6. Flask converts response to a human-readable sentence.

##  Query Matching

- Uses exact string match on `employee_name`.
- Filters leave requests where any overlap exists with `week_start` and `week_end`.
