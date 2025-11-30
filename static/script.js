// =============================
//  Pertanyaan & Rekomendasi (20 Soal)
// =============================
const questions = [
    "Networking",
    "Programming",
    "Linux",
    "Windows Security",
    "Incident Response",
    "Malware Analysis",
    "Reverse Engineering",
    "Cloud Security",
    "Risk Management",
    "Security Policy",
    "Teamwork",
    "Problem Solving",
    "Analytical Thinking",
    "Investigative Skill",
    "Communication Skill",
    "Blue Team",
    "Red Team",
    "Compliance Policy",
    "Cybersecurity Certifications",
    "Security Tools"
];

const questionDescriptions = {
    // 🧱 Dasar Teknis
    "Networking": "Apakah kamu tertarik memahami bagaimana komputer saling terhubung melalui jaringan, seperti cara kerja internet dan Wi-Fi?",
    "Programming": "Apakah kamu suka menulis logika dan membuat program untuk memecahkan masalah menggunakan bahasa seperti Python atau JavaScript?",
    "Linux": "Apakah kamu ingin mempelajari sistem operasi open-source seperti Linux yang sering digunakan oleh profesional keamanan siber?",
    "Windows Security": "Apakah kamu tertarik mengetahui bagaimana melindungi sistem Windows dari virus, serangan, dan ancaman digital?",
    "Incident Response": "Apakah kamu suka menganalisis dan menangani serangan siber ketika terjadi, layaknya tim tanggap darurat digital?",
    "Malware Analysis": "Apakah kamu tertarik membongkar virus dan malware untuk memahami cara kerjanya dan cara menanganinya?",
    "Reverse Engineering": "Apakah kamu suka menelusuri kembali cara kerja aplikasi atau sistem untuk menemukan celah keamanan tersembunyi?",
    "Cloud Security": "Apakah kamu ingin memahami cara menjaga keamanan data dan aplikasi yang disimpan di cloud seperti AWS atau Google Cloud?",
    "Risk Management": "Apakah kamu ingin belajar menilai risiko keamanan dan menyusun strategi untuk meminimalkan dampaknya pada organisasi?",
    "Security Policy": "Apakah kamu suka menyusun aturan dan kebijakan keamanan agar perusahaan tetap aman dari ancaman digital?",

    // 🧰 Soft Skill & Gaya Kerja
    "Teamwork": "Apakah kamu nyaman bekerja dalam tim dan berkolaborasi dengan orang lain untuk memecahkan masalah keamanan?",
    "Problem Solving": "Apakah kamu suka mencari solusi kreatif untuk mengatasi permasalahan kompleks dalam sistem?",
    "Analytical Thinking": "Apakah kamu mampu berpikir kritis dan sistematis dalam menganalisis ancaman keamanan?",
    "Investigative Skill": "Apakah kamu tertarik menelusuri penyebab serangan dan mengumpulkan bukti digital layaknya detektif siber?",
    "Communication Skill": "Apakah kamu mampu menjelaskan konsep keamanan dengan cara yang mudah dipahami oleh orang non-teknis?",

    // 🎯 Fokus & Sertifikasi
    "Blue Team": "Apakah kamu lebih tertarik menjadi bagian dari tim pertahanan (Blue Team) yang fokus pada melindungi sistem?",
    "Red Team": "Apakah kamu lebih tertarik menjadi bagian dari tim penyerang (Red Team) yang menguji keamanan sistem melalui simulasi serangan?",
    "Compliance Policy": "Apakah kamu tertarik dengan kebijakan keamanan dan regulasi seperti ISO 27001 atau GDPR?",
    "Cybersecurity Certifications": "Apakah kamu tertarik mendapatkan sertifikasi seperti CEH, Security+, atau OSCP?",
    "Security Tools": "Apakah kamu ingin menguasai tools keamanan seperti Wireshark, Burp Suite, dan Nmap?"
};

let currentQuestion = 0;
let selectedSkills = {};


// elemen DOM
const startScreen = document.getElementById("startScreen");
const careerForm = document.getElementById("careerForm");
const questionContainer = document.getElementById("questionContainer");
const nextBtn = document.getElementById("nextBtn");
const prevBtn = document.getElementById("prevBtn");
const resultDiv = document.getElementById("result");




// generate UUID (simple)
function uuidv4() {
    return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, function (c) {
        const r = Math.random() * 16 | 0,
            v = c === 'x' ? r : (r & 0x3 | 0x8);
        return v.toString(16);
    });
}

// simpan session per user di client
let sessionId = uuidv4();

// mulai
document.getElementById("startBtn").addEventListener("click", () => {
    startScreen.style.display = "none";
    careerForm.style.display = "block";
    showQuestion();
});

function showQuestion() {
    const skill = questions[currentQuestion];
    const imagePath = `/static/images/${skill.toLowerCase().replace(/ /g, "_")}.jpg`;

    questionContainer.innerHTML = `
        <div class="questions fade">
            <img 
                src="${imagePath}" 
                alt="${skill}" 
                class="question-img"
                onerror="this.onerror=null; this.src='/static/images/default.jpg';"
            >
            <div class="question-text">
                <p class="question-number">Pertanyaan ${currentQuestion + 1} dari ${questions.length}</p>
                <div class="question-block">
                    <p>${questionDescriptions[skill] || `Apakah kamu tertarik dengan ${skill}?`}</p>
                    
                    <p class="scale-labels">
                        <small>1 = Sangat Tidak Tertarik &nbsp;&nbsp; 2 = Kurang Tertarik &nbsp;&nbsp; 3 = Netral &nbsp;&nbsp; 4 = Tertarik &nbsp;&nbsp; 5 = Sangat Tertarik</small>
                    </p>
                    <div class="rating-options">
                        ${[1, 2, 3, 4, 5]
                        .map((i) => `
                            <label class="radio-option">
                            <input type="radio" name="skill-${currentQuestion}" value="${i}">
                            <span>${i}</span>
                            </label>
                        `).join("")}
                    </div>
                </div>
            </div>
        </div>
    `;

    // restore selected if exists
    const prev = selectedSkills[skill];
    if (prev) {
        const el = document.querySelector(`input[name="skill-${currentQuestion}"][value="${prev}"]`);
        if (el) el.checked = true;
    }

    prevBtn.style.display = currentQuestion > 0 ? "inline-block" : "none";
    nextBtn.textContent = currentQuestion === questions.length - 1 ? "Selesai" : "Berikutnya";

    // ✅ Progress bar
    const progress = Math.round(((currentQuestion + 1) / questions.length) * 100);
    document.getElementById("progressBar").style.width = `${progress}%`;
    document.getElementById("progressText").textContent =
        `${currentQuestion + 1} dari ${questions.length} (${progress}%)`;
}

function saveAnswer() {
    const skill = questions[currentQuestion];
    const val = document.querySelector(`input[name="skill-${currentQuestion}"]:checked`);
    selectedSkills[skill] = val ? parseInt(val.value) : 3; // kalau kosong, isi 3 (netral)
}


// navigasi
nextBtn.addEventListener("click", async () => {
    saveAnswer();
    if (currentQuestion < questions.length - 1) {
        currentQuestion++;
        showQuestion();
    } else {
        await submitAnswers();
    }
});

prevBtn.addEventListener("click", () => {
    saveAnswer();
    if (currentQuestion > 0) {
        currentQuestion--;
        showQuestion();
    }
});

// kirim jawaban ke backend
async function submitAnswers() {
    try {
        resultDiv.innerHTML = "<p>⏳ Sedang memproses rekomendasi karir dan analisis AI...</p>";

        const payload = {
            session_id: sessionId,
            skills: selectedSkills
        };

        const res = await fetch("/recommend", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify(payload)
        });

        if (!res.ok) throw new Error("Server error " + res.status);
        const data = await res.json();

        // tampilkan hasil rekomendasi
        let html = "<h2>Rekomendasi Karir</h2>";

        if (!data.careers || Object.keys(data.careers).length === 0) {
            html += "<p>Tidak ada karir yang cocok berdasarkan inputmu.</p>";
        } else {
            for (const [career, info] of Object.entries(data.careers)) {
                const lp = Array.isArray(info.skills) ? info.skills.join(" → ") : (info.skills || '-');
                html += `
                    <div class="career">
                        <h3>${career}</h3>
                        <p><strong>Learning Path:</strong> ${lp}</p>
                        <p><strong>Relevance:</strong> ${info.relevance ?? 0} &nbsp; | &nbsp; <strong>Match:</strong> ${info.match_score ?? 0}</p>
                    </div>
                `;
            }
        }

        // section AI explanation
        if (data.ai_explanation) {
            html += `
                <hr>
                <div class="ai-section">
                    <h3>🧠 Penjelasan & Rekomendasi AI</h3>
                    <div class="ai-answer">${marked.parse(data.ai_explanation)}</div>
                </div>
            `;
        }

        // tombol lihat graph (pakai session dari response jika ada)
        const sid = data.session_id || sessionId;
        sessionId = sid; // sinkronkan
        html += `
            <div class="graph-section" style="text-align:center; margin-top: 30px;">
                <button id="viewGraphBtn" class="back-btn">🕸️ Lihat Graph Karirmu</button>
            </div>
        `;

        // tampilkan hasil
        careerForm.style.display = "none";
        resultDiv.innerHTML = html;

        // tampilkan form review
        document.getElementById("reviewSection").style.display = "block";
        await loadReviews();

        // attach event untuk tombol lihat graph
        document.getElementById("viewGraphBtn").addEventListener("click", () => {
            window.open(`/graph_view?session=${encodeURIComponent(sessionId)}`, "_blank");
        });

        // event listener kembali ke awal
        const backBtn = document.getElementById("backToStartBtn");
        if (backBtn) {
            backBtn.addEventListener("click", () => {
                resultDiv.innerHTML = "";
                selectedSkills = {};
                currentQuestion = 0;
                document.getElementById("reviewSection").style.display = "none";
                startScreen.style.display = "block";
                careerForm.style.display = "none";
                window.scrollTo({
                    top: 0,
                    behavior: "smooth"
                });
            });
        }

    } catch (err) {
        console.error("Fetch error:", err);
        resultDiv.innerHTML = `<p style="color:red;">Terjadi error: ${err.message}</p>`;
    }
}


// review form (tetap)
async function handleReviewSubmit(e) {
    e.preventDefault();
    const rating = document.getElementById("rating").value;
    const comment = document.getElementById("comment").value;
    const username = document.getElementById("username").value || "Anonim";
    const submitBtn = document.querySelector("#reviewForm button[type='submit']");
    submitBtn.disabled = true;
    try {
        const res = await fetch("/review", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                username,
                rating,
                comment
            })
        });
        const data = await res.json();
        document.getElementById("reviewResult").innerHTML = `<p style="color:lightgreen;">${data.message}</p>`;
        document.getElementById("reviewForm").reset();
        await loadReviews();
    } catch (err) {
        document.getElementById("reviewResult").innerHTML = `<p style="color:red;">Gagal kirim review: ${err.message}</p>`;
    } finally {
        submitBtn.disabled = false;
    }
}

const reviewForm = document.getElementById("reviewForm");

window.addEventListener("DOMContentLoaded", () => {
    loadReviews();
    const reviewForm = document.getElementById("reviewForm");
    if (reviewForm) {
        reviewForm.addEventListener("submit", handleReviewSubmit, {
            once: false
        });
    }
});


async function loadReviews() {
    try {
        const res = await fetch("/reviews");
        const data = await res.json();
        const container = document.getElementById("reviewsContainer");
        let html = "";
        if (data.length === 0) {
            html = "<p>Belum ada review.</p>";
        } else {
            data.forEach((r) => {
                const stars = "⭐".repeat(r.rating);
                html += `
                    <div class="review-item">
                        <p><strong>${r.user}</strong> (${stars})</p>
                        <p>${r.comment}</p>
                        <hr>
                    </div>
                `;
            });
        }
        container.innerHTML = html;
    } catch (err) {
        console.error("Gagal ambil review:", err);
        document.getElementById("reviewsContainer").innerHTML = "<p style='color:red;'>Gagal memuat ulasan.</p>";
    }
}

window.addEventListener("DOMContentLoaded", loadReviews);