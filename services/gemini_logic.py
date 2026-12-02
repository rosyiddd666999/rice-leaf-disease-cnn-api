import google.generativeai as genai

from config import get_settings
from core.logging import get_logger

logger = get_logger(__name__)

HEALTHY_ADVICE = (
    "Padi Anda sehat. Jaga kebersihan saluran irigasi dan gunakan pupuk berimbang."
)
FALLBACK_ADVICE = "Saran penanganan sedang disiapkan, silakan cek riwayat nanti."


def get_rice_feedback(disease_name: str) -> str:
    if disease_name.lower() == "healthy":
        return HEALTHY_ADVICE

    settings = get_settings()
    if not settings.gemini_api_key:
        logger.warning("GEMINI_API_KEY tidak diset, memakai fallback.")
        return FALLBACK_ADVICE

    try:
        genai.configure(api_key=settings.gemini_api_key)
        model = genai.GenerativeModel(settings.gemini_model)
        prompt = (
            f"Berperanlah sebagai ahli pertanian. Berikan saran teknis untuk penyakit padi '{disease_name}' "
            f"dalam 3 poin: 1. Penyebab, 2. Gejala Utama, 3. Solusi Teknis. "
            f"Jawab langsung ke poinnya, jangan pakai kalimat pembuka."
        )
        response = model.generate_content(prompt)
        return response.text.strip()
    except Exception:
        logger.exception("Gemini request gagal, memakai fallback.")
        return FALLBACK_ADVICE
