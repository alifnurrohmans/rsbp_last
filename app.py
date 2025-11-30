from flask import Flask, render_template, request, jsonify
import json
import google.generativeai as genai
import numpy as np
from neo4j import GraphDatabase
from sklearn.preprocessing import MinMaxScaler
import uuid
import os
import spacy

app = Flask(__name__, template_folder="templates", static_folder="static")

# --- Konfig Gemini (sebaiknya gunakan env var) ---
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "AIzaSyDbzovFompBSiefS4X5ol_UIQmHLVhtFes")
genai.configure(api_key=GEMINI_API_KEY)

# --- Konfig Neo4j ---
NEO4J_URI = os.environ.get("NEO4J_URI", "neo4j://127.0.0.1:7687")
NEO4J_USER = os.environ.get("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.environ.get("NEO4J_PASSWORD", "12345678")

driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))


def run_query(query, params=None):
    params = params or {}
    try:
        with driver.session(database="neo4j") as session:
            result = session.run(query, params)
            rows = []
            for record in result:
                row = []
                for value in record.values():
                    if hasattr(value, "iso_format"):
                        row.append(value.iso_format())
                    elif hasattr(value, "items"):
                        props = {}
                        for k, v in value.items():
                            if hasattr(v, "iso_format"):
                                props[k] = v.iso_format()
                            else:
                                props[k] = v
                        row.append(props)
                    else:
                        row.append(value)
                rows.append(row)

            return {"data": {"values": rows}}
    except Exception as e:
        print("❌ Query gagal:", e)
        return {"data": {"values": []}}


# ------------------------------
# ML helper: normalisasi / scoring
# ------------------------------
def ml_calculate_interest(skills):
    """
    Simple ML-like step: normalisasi 1-5 -> 0-1 per skill.
    Bisa diganti nanti dengan model scikit-learn / joblib model.
    """
    if not skills:
        return {}
    values = np.array(list(skills.values())).astype(float).reshape(-1, 1)
    scaler = MinMaxScaler(feature_range=(0, 1))
    scaled = scaler.fit_transform(values).flatten()
    return dict(zip(skills.keys(), scaled.tolist()))


def calculate_career_score(skills, career_skills):
    # skills: original user raw 1-5 map OR ml_scores: 0-1
    # career_skills: list of skill names. Use raw numeric if present, else fallback 0
    match = [skills.get(s, 0) for s in career_skills]
    return float(np.mean(match)) if match else 0


def get_career(skill):
    query = """
    MATCH (s:Skill {name: $skill})-[:BUTUH]->(c:Karir)
    RETURN DISTINCT c.name AS karir
    """
    results = run_query(query, {"skill": skill})
    if not results:
        return []
    return [row[0] for row in results["data"]["values"]]


def get_learning_path(career):
    query = """
    MATCH path=(c:Karir {name: $career})-[:REQUIRES|PREREQUISITE*0..3]->(s:Skill)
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

# NER
nlp = spacy.load("en_core_web_sm")

def extract_entities_from_text(text):
    doc = nlp(text)
    careers, skills, certs, tools = set(), set(), set(), set()

    for ent in doc.ents:
        if ent.label_ in ["ORG", "PRODUCT"]:
            tools.add(ent.text)
        elif ent.label_ in ["JOB", "ROLE"]:
            careers.add(ent.text)
        elif ent.label_ in ["SKILL", "TECHNOLOGY"]:
            skills.add(ent.text)
        elif "cert" in ent.text.lower():
            certs.add(ent.text)

    # tambahan sederhana berbasis kata kunci
    keywords = text.split()
    for word in keywords:
        if "Security" in word and len(word) > 6:
            skills.add(word)
        if "Engineer" in word or "Analyst" in word:
            careers.add(word)

    return {"careers": careers, "skills": skills, "tools": tools, "certs": certs}


# ------------------------------
# Routes
# ------------------------------
@app.route("/")
def index():
    return render_template("index.html")

@app.route("/recommend", methods=["POST"])
def recommend():
    try:
        data = request.get_json()
        session_id = data.get("session_id") or str(uuid.uuid4())
        skills = data.get("skills", {})  # ex: {"Networking": 5, "Linux": 3, ...}

        # 1️⃣ ML step: hitung skor minat (0–1)
        ml_scores = ml_calculate_interest(skills)

        # 2️⃣ Bersihkan node lama untuk session ini
        run_query("""
        MATCH (u:UserInput {session:$session})
        DETACH DELETE u
        """, {"session": session_id})

        # 3️⃣ Simpan user input & interest (gunakan MERGE supaya idempotent)
        for skill, level in ml_scores.items():
            run_query("""
            MERGE (u:UserInput {session:$session})
            MERGE (s:Skill {name:$skill})
            MERGE (u)-[r:HAS_INTEREST]->(s)
            SET r.level=$level, r.timestamp=datetime()
            """, {"session": session_id, "skill": skill, "level": float(level)})

        # 4️⃣ Hitung rekomendasi sederhana berdasarkan minat tinggi
        all_careers = {}
        for skill, ml_score in ml_scores.items():
            if ml_score >= 0.5:  # threshold
                careers = get_career(skill)
                for career in careers:
                    path = get_learning_path(career)
                    if career not in all_careers:
                        all_careers[career] = {"skills": path, "relevance": 0}
                    all_careers[career]["relevance"] += ml_score

        # Normalisasi relevance
        if all_careers:
            max_rel = max(v["relevance"] for v in all_careers.values())
            for v in all_careers.values():
                v["relevance"] = round(v["relevance"] / (max_rel or 1), 2)

        # Hitung match_score berdasar raw input (1–5)
        for career, info in all_careers.items():
            skills_in_path = info["skills"]
            raw_scores = {k: float(v) for k, v in skills.items() if isinstance(v, (int, float))}
            base_scores = raw_scores if any(raw_scores.values()) else {k: ml_scores.get(k, 0) * 5 for k in ml_scores}
            score = calculate_career_score(base_scores, skills_in_path)
            info["match_score"] = round(score / 5.0, 2)

        # 5️⃣ Simpan karir & relasi Skill -> Karir
        for career, info in all_careers.items():
            run_query("MERGE (c:Karir {name:$career})", {"career": career})
            for skill in info["skills"]:
                run_query("""
                MERGE (s:Skill {name:$skill})
                MERGE (s)-[:BUTUH]->(c:Karir {name:$career})
                """, {"skill": skill, "career": career})

                run_query("""
                MATCH (u:UserInput {session:$session}), (c:Karir {name:$career})
                MERGE (u)-[r:RECOMMENDS {score:$score}]->(c)
                ON CREATE SET r.created_at=datetime()
                """, {"session": session_id, "career": career, "score": info["relevance"]})

        # 6️⃣ Prompt untuk Gemini
        prompt = f"""
        Kamu adalah konsultan karier di bidang Cybersecurity.

        Berikut hasil minat pengguna (0–1):
        {json.dumps(ml_scores, indent=2, ensure_ascii=False)}

        Buatkan:
        1. 3–5 karier yang paling cocok.
        2. Skill tambahan yang perlu dikembangkan.
        3. Tools dan teknologi yang relevan.
        4. Sertifikasi yang disarankan.
        Jelaskan alasannya secara singkat & profesional.
        """

        model = genai.GenerativeModel("gemini-2.5-flash")
        ai_response = model.generate_content(prompt)
        ai_text = getattr(ai_response, "text", "(tidak ada penjelasan)") or "(tidak ada penjelasan)"
        explanation = ai_text

        # 7️⃣ Ekstrak entitas dari teks LLM (NER)
        entities = extract_entities_from_text(ai_text)

        # 🔄 Simpan entitas baru ke Neo4j
        for skill in entities["skills"]:
            run_query("MERGE (s:Skill {name:$skill})", {"skill": skill})
        for career in entities["careers"]:
            run_query("MERGE (c:Karir {name:$career})", {"career": career})
        for cert in entities["certs"]:
            run_query("MERGE (x:Cert {name:$cert})", {"cert": cert})
        for tool in entities["tools"]:
            run_query("MERGE (t:Tool {name:$tool})", {"tool": tool})

        # 🔗 Relasi Skill → Karir
        for skill in entities["skills"]:
            for career in entities["careers"]:
                run_query("""
                MATCH (s:Skill {name:$skill}), (c:Karir {name:$career})
                MERGE (s)-[:BUTUH]->(c)
                """, {"skill": skill, "career": career})

        # 🔗 Tool → Skill
        for tool in entities["tools"]:
            for skill in entities["skills"]:
                run_query("""
                MATCH (t:Tool {name:$tool}), (s:Skill {name:$skill})
                MERGE (t)-[:DIGUNAKAN_DALAM]->(s)
                """, {"tool": tool, "skill": skill})

        # 🔗 Cert → Karir
        for cert in entities["certs"]:
            for career in entities["careers"]:
                run_query("""
                MATCH (x:Cert {name:$cert}), (c:Karir {name:$career})
                MERGE (x)-[:DISARANKAN_UNTUK]->(c)
                """, {"cert": cert, "career": career})

        # ✅ kembalikan hasil
        return jsonify({
            "session_id": session_id,
            "careers": all_careers,
            "ml_scores": ml_scores,
            "ai_explanation": explanation
        })

    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500



@app.route("/graph_view")
def graph_view():
    # halaman front-end yang akan menampilkan graph interaktif
    session = request.args.get("session", "")
    return render_template("graph.html", session=session)


@app.route("/graph_data")
def graph_data():
    session = request.args.get("session") or request.remote_addr

    query = """
    MATCH (u:UserInput {session: $session})-[r:HAS_INTEREST]->(s:Skill)
    OPTIONAL MATCH (s)-[:LEADS_TO|BUTUH]->(c:Karir)
    OPTIONAL MATCH (s)<-[:DIGUNAKAN_DALAM]-(t:Tool)
    OPTIONAL MATCH (x:Cert)-[:DISARANKAN_UNTUK]->(c)
    RETURN s.name AS skill, r.level AS level,
           c.name AS career, t.name AS tool, x.name AS cert
    """

    results = run_query(query, {"session": session})
    nodes, edges = [], []
    seen = set()

    for row in results["data"]["values"]:
        skill, level, career, tool, cert = row

        # --- Skill node ---
        if skill and f"skill:{skill}" not in seen:
            nodes.append({
                "id": f"skill:{skill}",
                "label": skill,
                "group": "skill",
                "title": f"Interest level: {level:.2f}" if level else ""
            })
            seen.add(f"skill:{skill}")

        # --- Career node ---
        if career and f"career:{career}" not in seen:
            nodes.append({
                "id": f"career:{career}",
                "label": career,
                "group": "career",
                "title": "Career node"
            })
            seen.add(f"career:{career}")

        # --- Tool node ---
        if tool and f"tool:{tool}" not in seen:
            nodes.append({
                "id": f"tool:{tool}",
                "label": tool,
                "group": "tool",
                "title": "Tool digunakan dalam skill"
            })
            seen.add(f"tool:{tool}")

        # --- Cert node ---
        if cert and f"cert:{cert}" not in seen:
            nodes.append({
                "id": f"cert:{cert}",
                "label": cert,
                "group": "cert",
                "title": "Sertifikasi disarankan"
            })
            seen.add(f"cert:{cert}")

        # --- Relasi antar node ---
        if career:
            edges.append({"from": f"skill:{skill}", "to": f"career:{career}"})
        if tool:
            edges.append({"from": f"tool:{tool}", "to": f"skill:{skill}"})
        if cert and career:
            edges.append({"from": f"cert:{cert}", "to": f"career:{career}"})

    # --- Node pusat: user ---
    user_id = f"user:{session}"
    nodes.append({
        "id": user_id,
        "label": "Kamu",
        "group": "user",
        "title": f"Session: {session}"
    })

    # Hubungkan user ke semua skill
    for n in nodes:
        if n["id"].startswith("skill:"):
            edges.append({"from": user_id, "to": n["id"]})

    return jsonify({"nodes": nodes, "edges": edges})



@app.route("/review", methods=["POST"])
def add_review():
    try:
        data = request.get_json()
        username = data.get("username", "Anonim")
        rating = int(data.get("rating", 0))
        comment = data.get("comment", "")

        # --- cek apakah user baru saja membuat review ---
        check_query = """
        MATCH (u:User {name: $username})-[:WROTE]->(r:Review)
        WHERE datetime().epochSeconds - r.created_at.epochSeconds < 10
        RETURN r LIMIT 1
        """
        check = run_query(check_query, {"username": username})

        if check["data"]["values"]:
            return jsonify({
                "message": "⚠️ Kamu baru saja menulis review. Tunggu beberapa detik sebelum kirim lagi."
            }), 429  # 429 Too Many Requests

        # --- kalau aman, buat review baru ---
        query = """
        MERGE (u:User {name: $username})
        MERGE (s:System {name: 'CareerPathCyberSecurity'})
        MERGE (r:Review {
            username: $username,
            comment: $comment,
            rating: $rating
        })
        ON CREATE SET r.created_at = datetime()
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
    RETURN coalesce(u.name, "Anonymous") AS user,
           r.rating AS rating,
           r.comment AS comment,
           r.created_at AS created_at
    ORDER BY r.created_at DESC
    LIMIT 20
    """
    results = run_query(query)
    if not results:
        return jsonify([])

    seen = set()
    data = []

    for row in results["data"]["values"]:
        username, rating, comment, created_at = row
        # bikin tuple unik dari 3 field
        key = (username.strip().lower(), str(rating), comment.strip().lower())

        if key not in seen:  # hanya tambah kalau belum ada
            seen.add(key)
            data.append({
                "user": username,
                "rating": rating,
                "comment": comment,
                "created_at": created_at
            })

    return jsonify(data[:5])  # tetap limit ke 5 unik teratas

@app.route("/all_reviews")
def all_reviews_page():
    """Halaman HTML menampilkan semua review user"""
    return render_template("all_reviews.html")

@app.route("/reviews_all_data", methods=["GET"])
def reviews_all_data():
    query = """
    MATCH (r:Review)-[:REVIEWS]->(s:System {name: "CareerPathCyberSecurity"})
    OPTIONAL MATCH (u:User)-[:WROTE]->(r)
    RETURN coalesce(u.name, "Anonymous") AS user,
           r.rating AS rating,
           r.comment AS comment,
           r.created_at AS created_at
    ORDER BY r.created_at DESC
    """
    results = run_query(query)
    if not results:
        return jsonify([])

    seen = set()
    data = []

    for row in results["data"]["values"]:
        username, rating, comment, created_at = row
        key = (username.strip().lower(), str(rating), comment.strip().lower())

        if key not in seen:
            seen.add(key)
            data.append({
                "user": username,
                "rating": rating,
                "comment": comment,
                "created_at": created_at
            })

    return jsonify(data)

# ping db doang
@app.route("/ping_db", methods=["GET"])
def ping_db():
    try:
        result = run_query("RETURN 1 AS ok")
        return jsonify({"db_status": "🟢 OK", "result": result})
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({"db_status": "🔴 ERROR", "error": str(e)})


if __name__ == "__main__":
    app.run(debug=True)
