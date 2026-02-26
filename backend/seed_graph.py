"""
Neo4j Seed Data Script.

Teaching: This script populates the graph database with realistic sample data.
Run it once after starting Neo4j: python seed_graph.py

The data model uses nodes (entities) and relationships (connections):

    (:Property)-[:IN]->(:Neighborhood)       "Property is in Neighborhood"
    (:Neighborhood)-[:HAS]->(:School)         "Neighborhood has School"
    (:Neighborhood)-[:NEAR]->(:Amenity)       "Neighborhood near Amenity"
    (:Property)-[:LISTED_BY]->(:Agent)        "Property listed by Agent"

Why this model? In real estate, everything is connected:
- A buyer wants a house → in a neighborhood → with good schools → near parks
- These are RELATIONSHIP queries, which is exactly what graph DBs optimize for.
"""

from neo4j import GraphDatabase

# Connection settings (match docker-compose.yml)
URI = "bolt://localhost:7687"
USER = "neo4j"
PASSWORD = "password"


def seed_database():
    driver = GraphDatabase.driver(URI, auth=(USER, PASSWORD))

    with driver.session() as session:
        # Clear existing data (idempotent — safe to run multiple times)
        print("Clearing existing data...")
        session.run("MATCH (n) DETACH DELETE n")

        # --- Create Neighborhoods ---
        print("Creating neighborhoods...")
        neighborhoods = [
            {"name": "Riverside", "city": "Austin", "walkability": 82, "crime_rate": "low"},
            {"name": "Cedar Park", "city": "Austin", "walkability": 68, "crime_rate": "low"},
            {"name": "Downtown", "city": "Austin", "walkability": 95, "crime_rate": "medium"},
            {"name": "Mueller", "city": "Austin", "walkability": 78, "crime_rate": "low"},
            {"name": "South Congress", "city": "Austin", "walkability": 88, "crime_rate": "low"},
            {"name": "Deep Ellum", "city": "Dallas", "walkability": 85, "crime_rate": "medium"},
            {"name": "Frisco", "city": "Dallas", "walkability": 60, "crime_rate": "low"},
        ]
        for n in neighborhoods:
            session.run(
                "CREATE (:Neighborhood {name: $name, city: $city, walkability: $walkability, crime_rate: $crime_rate})",
                **n,
            )

        # --- Create Schools ---
        print("Creating schools...")
        school_data = [
            ("Riverside", {"name": "Riverside Elementary", "rating": 9, "type": "elementary"}),
            ("Riverside", {"name": "Austin River High", "rating": 8, "type": "high_school"}),
            ("Cedar Park", {"name": "Cedar Park High", "rating": 8, "type": "high_school"}),
            ("Cedar Park", {"name": "Cypress Elementary", "rating": 9, "type": "elementary"}),
            ("Downtown", {"name": "Austin Central Academy", "rating": 7, "type": "k12"}),
            ("Mueller", {"name": "Mueller STEM Academy", "rating": 9, "type": "elementary"}),
            ("South Congress", {"name": "Travis Heights Elementary", "rating": 8, "type": "elementary"}),
            ("Deep Ellum", {"name": "Dallas Arts Academy", "rating": 7, "type": "high_school"}),
            ("Frisco", {"name": "Frisco Liberty High", "rating": 9, "type": "high_school"}),
            ("Frisco", {"name": "Frisco Discovery Elementary", "rating": 10, "type": "elementary"}),
        ]
        for neighborhood, school in school_data:
            session.run(
                """
                MATCH (n:Neighborhood {name: $neighborhood})
                CREATE (s:School {name: $name, rating: $rating, type: $type})
                CREATE (n)-[:HAS]->(s)
                """,
                neighborhood=neighborhood,
                **school,
            )

        # --- Create Amenities ---
        print("Creating amenities...")
        amenity_data = [
            ("Riverside", {"name": "Riverside Park", "type": "park"}),
            ("Riverside", {"name": "Metro Station Riverside", "type": "transit"}),
            ("Cedar Park", {"name": "Community Pool", "type": "recreation"}),
            ("Cedar Park", {"name": "Cedar Park Trail", "type": "park"}),
            ("Downtown", {"name": "City Park", "type": "park"}),
            ("Downtown", {"name": "General Hospital", "type": "hospital"}),
            ("Downtown", {"name": "Bus Terminal", "type": "transit"}),
            ("Mueller", {"name": "Mueller Lake Park", "type": "park"}),
            ("Mueller", {"name": "HEB Mueller", "type": "shopping"}),
            ("South Congress", {"name": "SoCo Trail", "type": "park"}),
            ("South Congress", {"name": "St. David's South", "type": "hospital"}),
            ("Deep Ellum", {"name": "Baylor Medical", "type": "hospital"}),
            ("Frisco", {"name": "Toyota Stadium", "type": "recreation"}),
            ("Frisco", {"name": "Stonebriar Mall", "type": "shopping"}),
        ]
        for neighborhood, amenity in amenity_data:
            session.run(
                """
                MATCH (n:Neighborhood {name: $neighborhood})
                CREATE (a:Amenity {name: $name, type: $type})
                CREATE (n)-[:NEAR]->(a)
                """,
                neighborhood=neighborhood,
                **amenity,
            )

        # --- Create Agents ---
        print("Creating agents...")
        agents = [
            {"name": "Sarah Johnson", "rating": 4.8, "specialization": "luxury"},
            {"name": "Mike Chen", "rating": 4.6, "specialization": "first_time_buyers"},
            {"name": "Lisa Rodriguez", "rating": 4.9, "specialization": "investment"},
            {"name": "David Kim", "rating": 4.5, "specialization": "relocation"},
        ]
        for a in agents:
            session.run(
                "CREATE (:Agent {name: $name, rating: $rating, specialization: $specialization})",
                **a,
            )

        # --- Create Properties ---
        print("Creating properties...")
        properties = [
            # Austin - Riverside
            {"name": "Riverside Cottage", "price": 425000, "bedrooms": 3, "sqft": 1800,
             "year_built": 2015, "description": "Charming 3-bed cottage with river views and updated kitchen",
             "neighborhood": "Riverside", "agent": "Sarah Johnson"},
            {"name": "Riverside Modern", "price": 485000, "bedrooms": 3, "sqft": 2000,
             "year_built": 2020, "description": "Sleek modern home with open floor plan and smart home features",
             "neighborhood": "Riverside", "agent": "Sarah Johnson"},

            # Austin - Cedar Park
            {"name": "Cedar Park Family Home", "price": 475000, "bedrooms": 4, "sqft": 2200,
             "year_built": 2018, "description": "Spacious family home with large backyard and modern finishes",
             "neighborhood": "Cedar Park", "agent": "Mike Chen"},
            {"name": "Cedar Park Starter", "price": 340000, "bedrooms": 3, "sqft": 1500,
             "year_built": 2012, "description": "Perfect starter home with granite counters and covered patio",
             "neighborhood": "Cedar Park", "agent": "Mike Chen"},

            # Austin - Downtown
            {"name": "Downtown Loft", "price": 389000, "bedrooms": 2, "sqft": 1200,
             "year_built": 2020, "description": "Modern loft in the heart of downtown with city views",
             "neighborhood": "Downtown", "agent": "Lisa Rodriguez"},
            {"name": "Congress Ave Condo", "price": 520000, "bedrooms": 2, "sqft": 1400,
             "year_built": 2022, "description": "Luxury condo with rooftop pool and concierge service",
             "neighborhood": "Downtown", "agent": "Lisa Rodriguez"},

            # Austin - Mueller
            {"name": "Mueller Eco Home", "price": 445000, "bedrooms": 3, "sqft": 1700,
             "year_built": 2019, "description": "Energy-efficient home in Austin's premier planned community",
             "neighborhood": "Mueller", "agent": "David Kim"},
            {"name": "Mueller Townhome", "price": 395000, "bedrooms": 3, "sqft": 1600,
             "year_built": 2021, "description": "Low-maintenance townhome walking distance to shops and parks",
             "neighborhood": "Mueller", "agent": "David Kim"},

            # Austin - South Congress
            {"name": "SoCo Bungalow", "price": 550000, "bedrooms": 2, "sqft": 1300,
             "year_built": 1965, "description": "Restored bungalow on trendy South Congress with character",
             "neighborhood": "South Congress", "agent": "Sarah Johnson"},

            # Dallas - Deep Ellum
            {"name": "Deep Ellum Loft", "price": 310000, "bedrooms": 1, "sqft": 900,
             "year_built": 2019, "description": "Industrial-chic loft in Dallas arts district",
             "neighborhood": "Deep Ellum", "agent": "Lisa Rodriguez"},

            # Dallas - Frisco
            {"name": "Frisco Estate", "price": 625000, "bedrooms": 5, "sqft": 3200,
             "year_built": 2021, "description": "Luxury estate with pool, media room, and top-rated schools",
             "neighborhood": "Frisco", "agent": "Mike Chen"},
            {"name": "Frisco Family Ranch", "price": 490000, "bedrooms": 4, "sqft": 2400,
             "year_built": 2017, "description": "Open-concept ranch home on large lot with great school access",
             "neighborhood": "Frisco", "agent": "David Kim"},
        ]

        for prop in properties:
            session.run(
                """
                MATCH (n:Neighborhood {name: $neighborhood})
                MATCH (ag:Agent {name: $agent})
                CREATE (p:Property {
                    name: $name, price: $price, bedrooms: $bedrooms,
                    sqft: $sqft, year_built: $year_built, description: $description
                })
                CREATE (p)-[:IN]->(n)
                CREATE (p)-[:LISTED_BY]->(ag)
                """,
                **prop,
            )

        # --- Create sample buyer for demo ---
        print("Creating sample buyer...")
        session.run("""
            CREATE (b:Buyer {name: 'Demo User', budget: 500000, timeline: '6 months'})
            WITH b
            MATCH (p:Property {name: 'Riverside Cottage'})
            CREATE (b)-[:INTERESTED_IN]->(p)
            WITH b
            MATCH (n:Neighborhood {name: 'Riverside'})
            CREATE (b)-[:PREFERS]->(n)
        """)

        # --- Verify ---
        counts = session.run("""
            MATCH (p:Property) WITH count(p) as properties
            MATCH (n:Neighborhood) WITH properties, count(n) as neighborhoods
            MATCH (s:School) WITH properties, neighborhoods, count(s) as schools
            MATCH (a:Amenity) WITH properties, neighborhoods, schools, count(a) as amenities
            MATCH (ag:Agent) WITH properties, neighborhoods, schools, amenities, count(ag) as agents
            RETURN properties, neighborhoods, schools, amenities, agents
        """).single()

        print(f"\nSeed complete!")
        print(f"  Properties: {counts['properties']}")
        print(f"  Neighborhoods: {counts['neighborhoods']}")
        print(f"  Schools: {counts['schools']}")
        print(f"  Amenities: {counts['amenities']}")
        print(f"  Agents: {counts['agents']}")

    driver.close()


if __name__ == "__main__":
    seed_database()
