import google.generativeai as genai

# Ganti dengan API key kamu
genai.configure(api_key="AIzaSyDbzovFompBSiefS4X5ol_UIQmHLVhtFes")

# Model valid (pastikan ini sesuai versi terbaru)
model = genai.GenerativeModel("gemini-1.5-flash")

prompt = "Halo Gemini, siapa kamu?"
response = model.generate_content(prompt)

print(response.text)

