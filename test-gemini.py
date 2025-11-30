import google.generativeai as genai

# 🔑 Masukkan API key kamu di sini
genai.configure(api_key="AIzaSyDbzovFompBSiefS4X5ol_UIQmHLVhtFes")

# Pastikan model yang tersedia
print("🔍 Daftar model yang tersedia:")
for m in genai.list_models():
    print("-", m.name)

print("\n🧠 Coba generate konten...")

try:
    model = genai.GenerativeModel("gemini-2.5-flash")
    response = model.generate_content("Halo Gemini, siapa kamu?")
    print("\n✅ Jawaban dari Gemini:")
    print(response.text)
except Exception as e:
    print("\n❌ Error:", e)
