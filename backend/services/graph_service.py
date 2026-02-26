"""
Neo4j Graph Database Service.

Teaching: Why graph DB over relational (SQL) for real estate?

In SQL, to find "3-bed houses near good schools in walkable neighborhoods"
you'd need 3+ JOIN operations across tables. As relationships get complex,
SQL queries become slow and hard to read.

In a graph DB, relationships ARE the data model:
    (Property)-[:IN]->(Neighborhood)-[:HAS]->(School)

This query reads like English:
    MATCH (p:Property)-[:IN]->(n:Neighborhood)-[:HAS]->(s:School)
    WHERE p.bedrooms >= 3 AND s.rating > 7

Graph DBs excel when:
- Data has many relationships (properties, neighborhoods, schools, agents)
- You need to traverse connections (2nd/3rd degree relationships)
- Relationship queries are your primary use case

Cypher is Neo4j's query language — it uses ASCII art patterns:
    (node)-[:RELATIONSHIP]->(otherNode)
"""

from neo4j import GraphDatabase

from config import settings


class GraphService:
    """
    Handles all Neo4j operations: connect, query, close.

    Teaching: This follows the same Repository Pattern as the LLM logger.
    The rest of the app calls graph_service.search_properties()
    without knowing anything about Cypher or Neo4j.
    """

    def __init__(self):
        self.driver = None

    def connect(self):
        """
        Teaching: Neo4j uses the Bolt protocol (bolt://) for fast communication.
        The driver manages a connection pool — it reuses connections instead of
        opening a new one for every query (much faster).
        """
        driver = GraphDatabase.driver(
            settings.neo4j_uri,
            auth=(settings.neo4j_user, settings.neo4j_password),
        )
        # Verify the connection actually works — only set self.driver if it does
        driver.verify_connectivity()
        self.driver = driver

    def close(self):
        if self.driver:
            self.driver.close()

    def is_connected(self) -> bool:
        if not self.driver:
            return False
        try:
            self.driver.verify_connectivity()
            return True
        except Exception:
            return False

    def search_properties(
        self,
        bedrooms: int | None = None,
        max_price: float | None = None,
        city: str | None = None,
        min_school_rating: float | None = None,
    ) -> list[dict]:
        """
        Search properties with optional filters using Cypher.

        Teaching — Cypher Query Breakdown:
        MATCH — find patterns in the graph
        WHERE — filter results
        OPTIONAL MATCH — like LEFT JOIN, include even if no match
        RETURN — what to send back
        ORDER BY — sort results
        LIMIT — cap the results

        We build the WHERE clause dynamically based on which filters
        the user provided. This is safe because we use parameters ($param)
        not string concatenation.
        """
        if not self.driver:
            return self._get_mock_data()

        # Build dynamic Cypher query
        where_clauses = []
        params = {}

        if bedrooms is not None:
            where_clauses.append("p.bedrooms >= $bedrooms")
            params["bedrooms"] = bedrooms

        if max_price is not None:
            where_clauses.append("p.price <= $max_price")
            params["max_price"] = max_price

        if city is not None:
            where_clauses.append("toLower(n.city) = toLower($city)")
            params["city"] = city

        where_str = "WHERE " + " AND ".join(where_clauses) if where_clauses else ""

        # Main query with optional school filter
        if min_school_rating is not None:
            query = f"""
                MATCH (p:Property)-[:IN]->(n:Neighborhood)-[:HAS]->(s:School)
                {where_str}{"AND" if where_str else "WHERE"} s.rating >= $min_school_rating
                OPTIONAL MATCH (p)-[:NEAR]->(a:Amenity)
                OPTIONAL MATCH (p)-[:LISTED_BY]->(ag:Agent)
                RETURN p, n, s, collect(DISTINCT a) as amenities, ag
                ORDER BY p.price ASC
                LIMIT 10
            """
            params["min_school_rating"] = min_school_rating
        else:
            query = f"""
                MATCH (p:Property)-[:IN]->(n:Neighborhood)
                {where_str}
                OPTIONAL MATCH (n)-[:HAS]->(s:School)
                OPTIONAL MATCH (p)-[:NEAR]->(a:Amenity)
                OPTIONAL MATCH (p)-[:LISTED_BY]->(ag:Agent)
                RETURN p, n, collect(DISTINCT s) as schools,
                       collect(DISTINCT a) as amenities, ag
                ORDER BY p.price ASC
                LIMIT 10
            """

        with self.driver.session() as session:
            result = session.run(query, **params)
            return [self._format_record(record) for record in result]

    def get_neighborhood_stats(self, neighborhood: str) -> dict | None:
        """
        Teaching: This query traverses relationships to aggregate
        neighborhood data — something graph DBs do naturally but
        would require complex JOINs in SQL.
        """
        if not self.driver:
            return None

        query = """
            MATCH (n:Neighborhood {name: $name})
            OPTIONAL MATCH (n)<-[:IN]-(p:Property)
            OPTIONAL MATCH (n)-[:HAS]->(s:School)
            OPTIONAL MATCH (n)-[:NEAR]->(a:Amenity)
            RETURN n,
                   count(DISTINCT p) as property_count,
                   avg(p.price) as avg_price,
                   collect(DISTINCT {name: s.name, rating: s.rating}) as schools,
                   collect(DISTINCT {name: a.name, type: a.type}) as amenities
        """
        with self.driver.session() as session:
            record = session.run(query, name=neighborhood).single()
            if record:
                n = record["n"]
                return {
                    "name": n["name"],
                    "city": n.get("city", ""),
                    "walkability": n.get("walkability", 0),
                    "crime_rate": n.get("crime_rate", ""),
                    "property_count": record["property_count"],
                    "avg_price": round(record["avg_price"], 0) if record["avg_price"] else 0,
                    "schools": record["schools"],
                    "amenities": record["amenities"],
                }
        return None

    def _format_record(self, record) -> dict:
        """Convert a Neo4j record into a clean dictionary."""
        p = record["p"]
        n = record["n"]
        ag = record.get("ag")

        result = {
            "property": {
                "name": p["name"],
                "price": p["price"],
                "bedrooms": p["bedrooms"],
                "sqft": p.get("sqft", 0),
                "year_built": p.get("year_built", 0),
                "description": p.get("description", ""),
            },
            "neighborhood": {
                "name": n["name"],
                "city": n.get("city", ""),
                "walkability": n.get("walkability", 0),
                "crime_rate": n.get("crime_rate", ""),
            },
        }

        # Handle schools (might be single or list depending on query)
        if "schools" in record.keys():
            result["schools"] = [
                {"name": s["name"], "rating": s.get("rating", 0)}
                for s in record["schools"]
                if s.get("name")
            ]
        elif "s" in record.keys() and record["s"]:
            s = record["s"]
            result["schools"] = [{"name": s["name"], "rating": s.get("rating", 0)}]
        else:
            result["schools"] = []

        # Amenities
        result["amenities"] = [
            {"name": a["name"], "type": a.get("type", "")}
            for a in record.get("amenities", [])
            if a.get("name")
        ]

        # Agent
        if ag:
            result["agent"] = {
                "name": ag["name"],
                "rating": ag.get("rating", 0),
                "specialization": ag.get("specialization", ""),
            }

        return result

    def _get_mock_data(self) -> list[dict]:
        """
        Teaching: Fallback data when Neo4j isn't running.
        This lets the app work even without Docker running —
        great for development and testing.
        """
        return [
            {
                "property": {
                    "name": "Riverside Cottage",
                    "price": 425000,
                    "bedrooms": 3,
                    "sqft": 1800,
                    "year_built": 2015,
                    "description": "Charming 3-bed cottage with river views",
                },
                "neighborhood": {
                    "name": "Riverside",
                    "city": "Austin",
                    "walkability": 82,
                    "crime_rate": "low",
                },
                "schools": [{"name": "Riverside Elementary", "rating": 9}],
                "amenities": [
                    {"name": "Riverside Park", "type": "park"},
                    {"name": "Metro Station", "type": "transit"},
                ],
            },
            {
                "property": {
                    "name": "Cedar Park Family Home",
                    "price": 475000,
                    "bedrooms": 4,
                    "sqft": 2200,
                    "year_built": 2018,
                    "description": "Spacious family home with modern finishes",
                },
                "neighborhood": {
                    "name": "Cedar Park",
                    "city": "Austin",
                    "walkability": 68,
                    "crime_rate": "low",
                },
                "schools": [{"name": "Cedar Park High", "rating": 8}],
                "amenities": [{"name": "Community Pool", "type": "recreation"}],
            },
            {
                "property": {
                    "name": "Downtown Loft",
                    "price": 389000,
                    "bedrooms": 2,
                    "sqft": 1200,
                    "year_built": 2020,
                    "description": "Modern loft in the heart of downtown",
                },
                "neighborhood": {
                    "name": "Downtown",
                    "city": "Austin",
                    "walkability": 95,
                    "crime_rate": "medium",
                },
                "schools": [{"name": "Austin Central Academy", "rating": 7}],
                "amenities": [
                    {"name": "City Park", "type": "park"},
                    {"name": "General Hospital", "type": "hospital"},
                    {"name": "Bus Terminal", "type": "transit"},
                ],
            },
        ]


# Singleton
graph_service = GraphService()
