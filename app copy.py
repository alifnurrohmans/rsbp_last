from flask import Flask, render_template, request, jsonify
import requests
from requests.auth import HTTPBasicAuth
import json
import google.generativeai as genai
from neo4j import GraphDatabase
import numpy as np

app = Flask(__name__)

# --- Konfig Gemini ---
GEMINI_API_KEY = "AIzaSyDbzovFompBSiefS4X5ol_UIQmHLVhtFes"
genai.configure(api_key=GEMINI_API_KEY)

driver = GraphDatabase.driver(
    "neo4j+s://c6ed9ff1.databases.rsb.io",
    auth=("neo4j", "mVC8W-V92bDF701-zXtYyzecYYm2OUu1gVjyyvr-Z7o")
)

def run_query(query, params={}):
    with driver.session(database="neo4j") as session:
        return session.run(query, params).data()



def calculate_career_score(skills, career_skills):
    match = [skills.get(s, 0) for s in career_skills]
    return np.mean(match) if match else 0

# def run_query(query, params={}):
#     payload = {
#         "statement": query,
#         "parameters": params
#     }
#     response = requests.post(
#         URL,
#         auth=HTTPBasicAuth(USER, PASSWORD),  # pakai neo4j
#         headers={
#             "Content-Type": "application/json",
#             "Accept": "application/json"
#         },
#         data=json.dumps(payload)
#     )
#     if response.status_code in (200, 202):
#         return response.json()
#     else:
#         print("❌ Query gagal")
#         print(response.status_code, response.text)
#         return None


def get_career(skill):
    query = """
    MATCH (s:Skill {name: $skill})-[:BUTUH]->(c:Karir)
    RETURN c.name AS karir
    """
    results = run_query(query, {"skill": skill})
    if not results:
        return []
    return [row[0] for row in results["data"]["values"]]

def get_learning_path(career):
    query = """
    MATCH path=(c:Karir {name: $career})-[:REQUIRES|PREREQUISITE*]->(s:Skill)
    RETURN [n IN nodes(path) WHERE n:Skill | n.name] AS path_skills
    """
    results = run_query(query, {"career": career})
    if not results:
        return []
    all_skills = []
    for row in results["data"]["values"]:
        for skill in row[0]:
            if skill not in all_skills:
                all_skills.append(skill)
    return all_skills


@app.route("/")
def index():
    return render_template("index.html")

@app.route("/recommend", methods=["POST"])
def recommend():
    try:
        data = request.get_json()
        print("DEBUG input dari frontend:", data)
        skills = data.get("skills", [])

        all_careers = {}

        # --- simpan preferensi pengguna ke Neo4j ---
        for skill, score in skills.items():
            query = """
            MERGE (u:UserInput {session: $session})
            MERGE (s:Skill {name: $skill})
            MERGE (u)-[r:HAS_INTEREST]->(s)
            SET r.level = $score, r.timestamp = datetime()
            """
            run_query(query, {
                "session": request.remote_addr,
                "skill": skill,
                "score": score
            })

        # --- proses rekomendasi karir berdasarkan minat ---
        for skill, score in skills.items():
            if score >= 3:  # ambil hanya skill dengan minat netral ke atas
                careers = get_career(skill)
                for career in careers:
                    path = get_learning_path(career)
                    if career not in all_careers:
                        all_careers[career] = {"skills": path, "relevance": 0}
                    # tambahkan bobot relevance (semakin tinggi skor skill → makin relevan)
                    all_careers[career]["relevance"] += score

        # normalisasi skor relevance agar mudah dibaca (0–1)
        if all_careers:
            max_rel = max(v["relevance"] for v in all_careers.values())
            for v in all_careers.values():
                v["relevance"] = round(v["relevance"] / max_rel, 2)

        # --- hitung skor kecocokan tiap karir berdasarkan minat user ---
        for career, data in all_careers.items():
            skills_in_path = data["skills"]
            score = calculate_career_score(skills, skills_in_path)
            data["match_score"] = round(score / 5, 2)  # normalisasi 0–1


        prompt = (
            "Pengguna memberikan skor minat (0–5) terhadap skill di bawah ini. "
            "Gunakan hanya skill dengan nilai ≥3 untuk rekomendasi utama, "
            "tetapi pertimbangkan juga nilai rendah (<3) sebagai konteks ketidaktertarikan. "
            "Buat analisis karir, saran belajar, dan evaluasi relevansi skill.\n\n"
            f"Data minat pengguna:\n{json.dumps(skills, indent=2, ensure_ascii=False)}\n\n"
            f"Hasil rekomendasi sistem (skill ≥3):\n{json.dumps(all_careers, indent=2, ensure_ascii=False)}"
        )


        model = genai.GenerativeModel("gemini-2.5-flash")
        ai_response = model.generate_content(prompt)
        explanation = ai_response.text if ai_response.text else "(tidak ada penjelasan)"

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
    query = """
    MATCH (r:Review)-[:REVIEWS]->(s:System {name: "CareerPathCyberSecurity"})
    OPTIONAL MATCH (u:User)-[:WROTE]->(r)
    RETURN coalesce(u.name, "Anonymous") AS user, r.rating AS rating, r.comment AS comment, r.created_at AS created_at
    ORDER BY r.created_at DESC
    LIMIT 10
    """
    results = run_query(query)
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
