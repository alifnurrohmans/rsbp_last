from flask import Flask, render_template, request, jsonify
import requests
from requests.auth import HTTPBasicAuth
import json
import time
import csv
import os
import google.generativeai as genai

app = Flask(__name__)

# === Konfigurasi API Gemini ===
GEMINI_API_KEY = "AIzaSyDbzovFompBSiefS4X5ol_UIQmHLVhtFes"  # ⬅️ ganti pakai key kamu
genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel("gemini-2.5-flash")

# === Konfigurasi Neo4j ===
URL = "https://c6ed9ff1.databases.neo4j.io/db/neo4j/query/v2"
USER = "neo4j"
PASSWORD = "mVC8W-V92bDF701-zXtYyzecYYm2OUu1gVjyyvr-Z7o"  # ⬅️ ganti pakai password kamu


def run_query(query, params={}):
    """Jalankan query ke Neo4j dan catat waktu eksekusinya."""
    payload = {"statement": query, "parameters": params}
    start_time = time.time()
    response = requests.post(
        URL,
        auth=HTTPBasicAuth(USER, PASSWORD),
        headers={"Content-Type": "application/json", "Accept": "application/json"},
        data=json.dumps(payload)
    )
    duration = round(time.time() - start_time, 3)
    if response.status_code in (200, 202):
        return response.json(), duration
    else:
        print("❌ Query gagal:", response.status_code, response.text)
        return None, duration


def get_career(skill):
    query = """
    MATCH (s:Skill {name: $skill})-[:BUTUH]->(c:Karir)
    RETURN c.name AS karir
    """
    results, t = run_query(query, {"skill": skill})
    if not results:
        return [], t
    return [row[0] for row in results["data"]["values"]], t


def get_learning_path(career):
    query = """
    MATCH path=(c:Karir {name: $career})-[:REQUIRES|PREREQUISITE*]->(s:Skill)
    RETURN [n IN nodes(path) WHERE n:Skill | n.name] AS path_skills
    """
    results, t = run_query(query, {"career": career})
    if not results:
        return [], t

    all_skills = []
    for row in results["data"]["values"]:
        for skill in row[0]:
            if skill not in all_skills:
                all_skills.append(skill)
    return all_skills, t


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/recommend", methods=["POST"])
def recommend():
    """Endpoint utama untuk rekomendasi karir dan learning path."""
    try:
        total_start = time.time()
        data = request.get_json()
        skills = data.get("skills", [])
        print("DEBUG input:", skills)

        all_careers = {}
        total_neo4j_time = 0

        # === Query Neo4j ===
        for skill in skills:
            careers, t1 = get_career(skill)
            total_neo4j_time += t1
            for career in careers:
                path, t2 = get_learning_path(career)
                total_neo4j_time += t2
                all_careers[career] = path

        # === Panggil Gemini ===
        prompt = (
            "Berikan penjelasan komprehensif dan inspiratif dari hasil rekomendasi karir berikut. "
            "Tambahkan deskripsi tiap karir, makna skill dalam learning path, dan rekomendasi sumber belajar dengan link yang relevan. "
            "Gunakan format HTML yang rapi dan mudah dibaca.\n\n"
            f"Hasil rekomendasi:\n{json.dumps(all_careers, indent=2, ensure_ascii=False)}"
        )

        gemini_start = time.time()
        response = model.generate_content(prompt)
        gemini_time = round(time.time() - gemini_start, 3)

        explanation = response.text if response.text else "(tidak ada penjelasan)"
        total_time = round(time.time() - total_start, 3)

        # === Simpan hasil pengujian performa ke file CSV (untuk metrik evaluasi) ===
        log_path = "logs"
        os.makedirs(log_path, exist_ok=True)
        log_file = os.path.join(log_path, "performance_log.csv")

        with open(log_file, "a", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            if f.tell() == 0:
                writer.writerow(["timestamp", "neo4j_time", "gemini_time", "total_time"])
            writer.writerow([
                time.strftime("%Y-%m-%d %H:%M:%S"),
                total_neo4j_time, gemini_time, total_time
            ])

        # === Kembalikan hasil ke frontend (tanpa timing info) ===
        return jsonify({
            "careers": all_careers,
            "ai_explanation": explanation
        })

    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500


@app.route("/review", methods=["POST"])
def add_review():
    """Simpan ulasan pengguna ke Neo4j."""
    try:
        data = request.get_json()
        username = data.get("username", "Anonim")
        rating = int(data.get("rating", 0))
        comment = data.get("comment", "")

        query = """
        MERGE (u:User {name: $username})
        MERGE (s:System {name: 'CareerPathCyberSecurity'})
        CREATE (r:Review {
            rating: $rating,
            comment: $comment,
            created_at: datetime()
        })
        MERGE (u)-[:WROTE]->(r)
        MERGE (r)-[:REVIEWS]->(s)
        RETURN r
        """
        run_query(query, {
            "username": username,
            "rating": rating,
            "comment": comment
        })
        return jsonify({"message": "✅ Review berhasil disimpan!"})

    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500


@app.route("/reviews", methods=["GET"])
def get_reviews():
    """Ambil 10 ulasan terbaru dari database."""
    query = """
    MATCH (r:Review)-[:REVIEWS]->(s:System {name: "CareerPathCyberSecurity"})
    OPTIONAL MATCH (u:User)-[:WROTE]->(r)
    RETURN coalesce(u.name, "Anonymous") AS user, r.rating AS rating,
           r.comment AS comment, r.created_at AS created_at
    ORDER BY r.created_at DESC
    LIMIT 10
    """
    results, _ = run_query(query)
    if not results:
        return jsonify([])

    data = []
    for row in results["data"]["values"]:
        data.append({
            "user": row[0],
            "rating": row[1],
            "comment": row[2],
            "created_at": row[3]
        })
    return jsonify(data)


if __name__ == "__main__":
    app.run(debug=True)
