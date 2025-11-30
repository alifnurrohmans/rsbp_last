# test_neo4j.py
from neo4j import GraphDatabase

# --- Konfigurasi Neo4j Lokal ---
NEO4J_URI = "neo4j://127.0.0.1:7687"   # atau "bolt://localhost:7687"
NEO4J_USER = "neo4j"
NEO4J_PASSWORD = "12345678"            # ganti sesuai password kamu

# --- Inisialisasi driver ---
driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))

def test_connection():
    try:
        with driver.session(database="neo4j") as session:
            result = session.run("RETURN 1 AS ok").single()
            print("✅ Koneksi berhasil! Hasil query:", result["ok"])
    except Exception as e:
        print("❌ Gagal konek ke Neo4j:")
        print(e)
    finally:
        driver.close()

def test_write():
    with driver.session(database="neo4j") as session:
        session.run("CREATE (t:Test {name: 'Coba Neo4j'})")
        result = session.run("MATCH (t:Test) RETURN count(t) AS jumlah").single()
        print(f"✅ Node Test berhasil dibuat! Total: {result['jumlah']} node.")

if __name__ == "__main__":
    test_connection()
    test_write()

